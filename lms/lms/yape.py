import hashlib
import hmac
import json
import re
import time
import urllib.parse
import urllib.request
import frappe
from frappe import _
from frappe.utils import now_datetime
from frappe.utils.file_manager import save_file
from frappe.utils.pdf import get_pdf
from html import escape
from lms.lms.utils import complete_enrollment, get_lms_route


def _get_payment(payment_name):
    if not payment_name:
        frappe.throw(_("Payment record is required."))

    payment = frappe.get_doc("LMS Payment", payment_name)

    if payment.member != frappe.session.user:
        frappe.throw(_("You are not authorized to access this payment."), frappe.PermissionError)

    return payment


def _require_reviewer():
    user = frappe.session.user
    roles = set(frappe.get_roles(user))

    if user != "Administrator" and not (
        "System Manager" in roles or "Moderator" in roles
    ):
        frappe.throw(_("Only authorized reviewers can manage Yape payments."), frappe.PermissionError)


def _get_yape_gateway_config():
    provider = (frappe.conf.get("yape_gateway_provider") or "sandbox").lower()
    return {
        "provider": provider,
        "culqi_public_key": frappe.conf.get("culqi_public_key") or "",
        "culqi_secret_key": frappe.conf.get("culqi_secret_key") or "",
        "webhook_secret": frappe.conf.get("yape_webhook_secret") or "ccomunes_sandbox_secret",
    }


def _finalize_automated_yape_payment(payment, operation_number: str, channel: str):
    if payment.payment_status == "Approved" and payment.payment_received:
        return

    if not payment.payment_for_document_type or not payment.payment_for_document:
        frappe.throw(_("El pago no tiene un curso o grupo asociado."))

    frappe.db.set_value(
        "LMS Payment",
        payment.name,
        {
            "yape_operation_number": operation_number,
            "payment_received": 1,
            "payment_status": "Approved",
            "payment_submitted_on": now_datetime(),
            "payment_verified_on": now_datetime(),
            "payment_admin_notes": f"Verificado automáticamente ({channel}) - Op: {operation_number}",
        },
    )

    complete_enrollment(
        payment.name,
        payment.payment_for_document_type,
        payment.payment_for_document,
    )


def _get_redirect_after_payment(payment) -> str:
    doc_type = payment.payment_for_document_type
    doc_name = payment.payment_for_document
    if doc_type == "LMS Course" and doc_name:
        return get_lms_route(f"courses/{doc_name}")
    if doc_type == "LMS Batch" and doc_name:
        return get_lms_route(f"batches/{doc_name}")
    return get_lms_route("courses")


@frappe.whitelist()
def verify_yape_approval_code(payment_name: str, phone_number: str, approval_code: str):
    """Valida celular + código de aprobación de 6 dígitos estilo Págalo.pe."""
    frappe.db.sql(
        "SELECT name FROM `tabLMS Payment` WHERE name = %s FOR UPDATE",
        payment_name,
    )
    payment = _get_payment(payment_name)

    if payment.payment_method != "Yape":
        frappe.throw(_("Este registro no corresponde a un pago con Yape."))

    if payment.payment_received or payment.payment_status == "Approved":
        return {
            "success": True,
            "payment_name": payment.name,
            "payment_status": "Approved",
            "redirect_to": _get_redirect_after_payment(payment),
            "message": _("Este pago ya fue verificado previamente."),
        }

    phone = re.sub(r"\D", "", phone_number or "")
    code = re.sub(r"\D", "", approval_code or "")

    if not re.match(r"^9\d{8}$", phone):
        frappe.throw(_("Ingresa un número de celular Yape válido de 9 dígitos (inicia con 9)."))

    if not re.match(r"^\d{6}$", code):
        frappe.throw(_("Ingresa el código de aprobación de 6 dígitos generado en tu app Yape."))

    amount_value = float(getattr(payment, "amount_with_gst", None) or payment.amount or 0)
    if amount_value <= 0:
        frappe.throw(_("El importe del pago debe ser mayor a 0."))

    cfg = _get_yape_gateway_config()

    if cfg["provider"] == "culqi" and cfg["culqi_secret_key"] and cfg["culqi_public_key"]:
        token_payload = json.dumps({
            "number_phone": phone,
            "otp": code,
            "amount": int(round(amount_value * 100)),
        }).encode("utf-8")
        token_req = urllib.request.Request(
            "https://secure.culqi.com/v2/tokens/yape",
            data=token_payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {cfg['culqi_public_key']}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(token_req, timeout=15) as resp:
                token_data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            frappe.throw(_("No se pudo validar el código Yape en Culqi: {0}").format(str(exc)))

        token_id = token_data.get("id")
        if not token_id:
            frappe.throw(_("Código de aprobación Yape inválido o expirado."))

        charge_payload = json.dumps({
            "amount": int(round(amount_value * 100)),
            "currency_code": payment.currency or "PEN",
            "email": payment.member,
            "source_id": token_id,
            "metadata": {"lms_payment": payment.name},
        }).encode("utf-8")
        charge_req = urllib.request.Request(
            "https://api.culqi.com/v2/charges",
            data=charge_payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {cfg['culqi_secret_key']}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(charge_req, timeout=15) as resp:
                charge_data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            frappe.throw(_("El cobro Yape fue rechazado por la pasarela: {0}").format(str(exc)))

        operation_number = str(
            charge_data.get("reference_code") or charge_data.get("id") or f"CQ-{int(time.time())}"
        )
    else:
        if code == "000000":
            frappe.throw(_("Código de aprobación rechazado por Yape (código de prueba inválido: 000000)."))
        operation_number = f"YP-{int(time.time())}-{code[:3]}"

    duplicate = frappe.db.exists(
        "LMS Payment",
        {"yape_operation_number": operation_number, "name": ["!=", payment.name]},
    )
    if duplicate:
        frappe.throw(_("Este número de operación ya fue registrado anteriormente."))

    _finalize_automated_yape_payment(
        payment,
        operation_number=operation_number,
        channel=f"Código Yape ({phone[:3]}***{phone[-3:]})",
    )

    return {
        "success": True,
        "payment_name": payment.name,
        "payment_status": "Approved",
        "operation_number": operation_number,
        "redirect_to": _get_redirect_after_payment(payment),
        "message": _("¡Pago verificado con éxito! Ya tienes acceso al curso."),
    }


@frappe.whitelist()
def get_yape_qr_session(payment_name: str):
    """Genera los datos del QR dinámico vinculado al pago para lectura y polling."""
    payment = _get_payment(payment_name)

    if payment.payment_method != "Yape":
        frappe.throw(_("Este registro no corresponde a un pago con Yape."))

    amount_value = float(getattr(payment, "amount_with_gst", None) or payment.amount or 0)
    currency = payment.currency or "PEN"
    cfg = _get_yape_gateway_config()

    qr_payload = (
        f"0002010102123932CCOMUNES-{payment.name}"
        f"520482995303604540{amount_value:.2f}5802PE5914CCOMUNES PERU6004LIMA6304"
    )
    qr_image_url = (
        "https://api.qrserver.com/v1/create-qr-code/?size=280x280&data="
        + urllib.parse.quote(qr_payload, safe="")
    )

    return {
        "payment_name": payment.name,
        "amount": amount_value,
        "currency": currency,
        "qr_payload": qr_payload,
        "qr_image_url": qr_image_url,
        "personal_qr_url": "/assets/lms/images/PayYapeQR.jpeg",
        "expires_in": 300,
        "is_sandbox": cfg["provider"] == "sandbox",
        "payment_status": payment.payment_status,
        "payment_received": payment.payment_received,
        "redirect_to": _get_redirect_after_payment(payment),
    }


@frappe.whitelist()
def check_yape_payment_status(payment_name: str):
    """Consulta ligera para polling en tiempo real mientras el alumno escanea el QR."""
    payment = _get_payment(payment_name)
    return {
        "payment_name": payment.name,
        "payment_status": payment.payment_status,
        "payment_received": payment.payment_received,
        "operation_number": getattr(payment, "yape_operation_number", None),
        "redirect_to": _get_redirect_after_payment(payment),
    }


@frappe.whitelist()
def simulate_yape_qr_scan(payment_name: str):
    """Permite probar la lectura del QR en modo sandbox sin cuenta real de pasarela."""
    cfg = _get_yape_gateway_config()
    if cfg["provider"] != "sandbox":
        frappe.throw(_("La simulación solo está habilitada en entorno sandbox."))

    frappe.db.sql(
        "SELECT name FROM `tabLMS Payment` WHERE name = %s FOR UPDATE",
        payment_name,
    )
    payment = _get_payment(payment_name)

    if payment.payment_received or payment.payment_status == "Approved":
        return {
            "success": True,
            "payment_status": "Approved",
            "redirect_to": _get_redirect_after_payment(payment),
        }

    op_num = f"YP-QR-{int(time.time())}"
    _finalize_automated_yape_payment(payment, operation_number=op_num, channel="QR Dinámico Yape")

    return {
        "success": True,
        "payment_status": "Approved",
        "operation_number": op_num,
        "redirect_to": _get_redirect_after_payment(payment),
        "message": _("Lectura de QR confirmada. Pago verificado automáticamente."),
    }


@frappe.whitelist(allow_guest=True)
def yape_gateway_webhook():
    """Webhook receptor para confirmaci?n autom?tica al escanear QR o recibir notificaci?n Yape."""
    raw_body = frappe.request.get_data(as_text=True) or json.dumps(dict(frappe.form_dict))
    cfg = _get_yape_gateway_config()

    signature = frappe.get_request_header("X-Yape-Signature") or ""
    if cfg["webhook_secret"] and signature:
        expected = hmac.new(
            cfg["webhook_secret"].encode("utf-8"),
            raw_body.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, signature):
            frappe.throw(_("Firma de webhook inv?lida."), frappe.AuthenticationError)

    try:
        payload = json.loads(raw_body)
    except Exception:
        payload = dict(frappe.form_dict)

    notif_text = f"{payload.get('title') or ''} {payload.get('notification_text') or payload.get('text') or ''}".strip()
    payment_name = payload.get("payment_name") or (payload.get("metadata") or {}).get("lms_payment")
    status = (payload.get("status") or payload.get("event") or "").lower()
    operation_number = str(payload.get("operation_number") or payload.get("id") or f"YAPE-{int(time.time())}")

    if not payment_name and notif_text:
        if "yape" not in notif_text.lower() and "envi?" not in notif_text.lower() and "yape?" not in notif_text.lower():
            return {"received": True, "ignored": True, "reason": "No es notificaci?n de ingreso Yape"}

        match = re.search(r"(?:S/|PEN|\$)\s*(\d+(?:[.,]\d{1,2})?)", notif_text, re.IGNORECASE)
        if not match:
            return {"received": True, "ignored": True, "reason": "Monto no detectado", "text": notif_text}

        amount_val = round(float(match.group(1).replace(",", ".")), 2)
        pending = frappe.get_all(
            "LMS Payment",
            filters={
                "payment_method": "Yape",
                "payment_received": 0,
                "payment_status": ["in", ["Pending", "Submitted", ""]],
                "amount": amount_val,
            },
            fields=["name"],
            order_by="creation desc",
            limit=1,
        )
        if not pending:
            return {"received": True, "ignored": True, "reason": f"Sin orden pendiente por {amount_val}"}

        payment_name = pending[0]["name"]
        status = "paid"

    if not payment_name or not frappe.db.exists("LMS Payment", payment_name):
        frappe.throw(_("Orden de pago no encontrada."))

    if status in ("paid", "approved", "succeeded", "charge.succeeded"):
        frappe.db.sql(
            "SELECT name FROM `tabLMS Payment` WHERE name = %s FOR UPDATE",
            payment_name,
        )
        payment = frappe.get_doc("LMS Payment", payment_name)
        _finalize_automated_yape_payment(payment, operation_number=operation_number, channel="QR Personal Yape (Auto)")

    return {"received": True, "payment_name": payment_name, "status": status}


@frappe.whitelist()
def submit_yape_receipt(payment_name: str, operation_number: str, receipt_url: str):
    payment = _get_payment(payment_name)

    if payment.payment_method != "Yape":
        frappe.throw(_("This payment is not configured for Yape."))

    if payment.payment_received or payment.payment_status in ("Submitted", "Approved"):
        frappe.throw(_("This payment has already been submitted or processed."))

    if payment.payment_status == "Rejected":
        frappe.throw(_("This payment was rejected. Contact the administrator."))

    operation_number = (operation_number or "").strip()
    receipt_url = (receipt_url or "").strip()

    if not operation_number:
        frappe.throw(_("Enter the Yape operation number."))

    if not receipt_url:
        frappe.throw(_("Upload the payment receipt."))

    duplicate = frappe.db.exists(
        "LMS Payment",
        {
            "yape_operation_number": operation_number,
            "name": ["!=", payment.name],
        },
    )
    if duplicate:
        frappe.throw(_("This Yape operation number has already been used."))

    receipt = frappe.db.get_value(
        "File",
        {"file_url": receipt_url, "owner": frappe.session.user},
        ["name", "is_private"],
        as_dict=True,
    )

    if not receipt or not receipt.is_private:
        frappe.throw(_("The receipt must be uploaded as a private file owned by your account."))

    frappe.db.set_value(
        "File",
        receipt.name,
        {
            "attached_to_doctype": "LMS Payment",
            "attached_to_name": payment.name,
            "attached_to_field": "payment_receipt",
        },
    )

    frappe.db.set_value(
        "LMS Payment",
        payment.name,
        {
            "yape_operation_number": operation_number,
            "payment_receipt": receipt_url,
            "payment_status": "Submitted",
            "payment_submitted_on": now_datetime(),
        },
    )

    return {
        "success": True,
        "payment_name": payment.name,
        "payment_status": "Submitted",
        "message": _("Receipt submitted. Your payment is awaiting verification."),
    }


@frappe.whitelist()
def approve_yape_payment(payment_name: str):
    _require_reviewer()

    frappe.db.sql(
        "SELECT name FROM `tabLMS Payment` WHERE name = %s FOR UPDATE",
        payment_name,
    )

    payment = frappe.get_doc("LMS Payment", payment_name)

    if payment.payment_method != "Yape":
        frappe.throw(_("This is not a Yape payment."))

    if payment.payment_status == "Approved" and payment.payment_received:
        return {"success": True, "message": _("This payment was already approved.")}

    if payment.payment_status != "Submitted":
        frappe.throw(_("Only submitted payments can be approved."))

    if not payment.yape_operation_number or not payment.payment_receipt:
        frappe.throw(_("The operation number and receipt are required."))

    if not payment.payment_for_document_type or not payment.payment_for_document:
        frappe.throw(_("The payment is missing its course or batch reference."))

    frappe.db.set_value(
        "LMS Payment",
        payment.name,
        {
            "payment_received": 1,
            "payment_status": "Approved",
            "payment_verified_by": frappe.session.user,
            "payment_verified_on": now_datetime(),
        },
    )

    complete_enrollment(
        payment.name,
        payment.payment_for_document_type,
        payment.payment_for_document,
    )

    return {
        "success": True,
        "payment_name": payment.name,
        "payment_status": "Approved",
        "message": _("Payment approved and enrollment processed."),
    }


@frappe.whitelist()
def reject_yape_payment(payment_name: str, reason: str):
    _require_reviewer()

    if not reason or not reason.strip():
        frappe.throw(_("Provide a reason for rejecting the payment."))

    frappe.db.sql(
        "SELECT name FROM `tabLMS Payment` WHERE name = %s FOR UPDATE",
        payment_name,
    )

    payment = frappe.get_doc("LMS Payment", payment_name)

    if payment.payment_method != "Yape":
        frappe.throw(_("This is not a Yape payment."))

    if payment.payment_received or payment.payment_status == "Approved":
        frappe.throw(_("An approved payment cannot be rejected."))

    if payment.payment_status != "Submitted":
        frappe.throw(_("Only submitted payments can be rejected."))

    frappe.db.set_value(
        "LMS Payment",
        payment.name,
        {
            "payment_status": "Rejected",
            "payment_admin_notes": reason.strip(),
            "payment_verified_by": frappe.session.user,
            "payment_verified_on": now_datetime(),
        },
    )

    return {
        "success": True,
        "payment_name": payment.name,
        "payment_status": "Rejected",
        "message": _("Payment rejected."),
    }


@frappe.whitelist()
def get_yape_payment(payment_name: str):
    """Return only the authenticated user's Yape payment details."""
    payment = _get_payment(payment_name)

    if payment.payment_method != "Yape":
        frappe.throw(_("This record is not a Yape payment."))

    return {
        "name": payment.name,
        "member": payment.member,
        "payment_method": payment.payment_method,
        "payment_status": payment.payment_status,
        "payment_received": payment.payment_received,
        "amount": payment.amount,
        "amount_with_gst": getattr(payment, "amount_with_gst", None),
        "currency": payment.currency,
        "yape_operation_number": getattr(payment, "yape_operation_number", None),
        "payment_for_document_type": getattr(payment, "payment_for_document_type", None),
        "payment_for_document": getattr(payment, "payment_for_document", None),
        "payment_submitted_on": getattr(payment, "payment_submitted_on", None),
        "payment_verified_on": getattr(payment, "payment_verified_on", None),
        "payment_admin_notes": getattr(payment, "payment_admin_notes", None),
        "redirect_to": _get_redirect_after_payment(payment),
    }


@frappe.whitelist()
def get_pending_yape_payments(start: int = 0, page_length: int = 50):
    """
    Return submitted Yape payments for authorized reviewers only.
    """
    _require_reviewer()

    try:
        start = int(start)
        page_length = int(page_length)
    except (TypeError, ValueError):
        frappe.throw(_("Invalid pagination parameters."))

    if start < 0:
        frappe.throw(_("The start position cannot be negative."))

    if page_length < 1:
        frappe.throw(_("Page length must be greater than zero."))

    page_length = min(page_length, 100)

    payments = frappe.get_all(
        "LMS Payment",
        filters={
            "payment_method": "Yape",
            "payment_status": "Submitted",
            "payment_received": 0,
        },
        fields=[
            "name",
            "member",
            "billing_name",
            "payment_for_document_type",
            "payment_for_document",
            "amount",
            "currency",
            "yape_operation_number",
            "payment_receipt",
            "payment_submitted_on",
            "creation",
        ],
        order_by="payment_submitted_on asc, creation asc",
        start=start,
        limit=page_length + 1,
    )

    has_more = len(payments) > page_length
    payments = payments[:page_length]

    return {
        "data": payments,
        "pagination": {
            "start": start,
            "page_length": page_length,
            "has_more": has_more,
        },
    }