import json
import frappe
from frappe import _
from frappe.utils import now_datetime, flt


def ensure_grade_review_doctype():
    if frappe.db.exists("DocType", "LMS Grade Review Request"):
        return

    doc = frappe.get_doc({
        "doctype": "DocType",
        "name": "LMS Grade Review Request",
        "module": "LMS",
        "custom": 1,
        "autoname": "hash",
        "fields": [
            {"fieldname": "course", "label": "Curso", "fieldtype": "Link", "options": "LMS Course", "reqd": 1, "in_list_view": 1},
            {"fieldname": "student", "label": "Estudiante", "fieldtype": "Link", "options": "User", "reqd": 1, "in_list_view": 1},
            {"fieldname": "student_name", "label": "Nombre del Estudiante", "fieldtype": "Data", "in_list_view": 1},
            {"fieldname": "evaluation_type", "label": "Tipo de Evaluación", "fieldtype": "Select", "options": "Tarea\nCuestionario\nNota Final / Acta", "default": "Tarea", "in_list_view": 1},
            {"fieldname": "evaluation_reference", "label": "Evaluación / Sesión", "fieldtype": "Data", "in_list_view": 1},
            {"fieldname": "submission_doctype", "label": "DocType Entrega", "fieldtype": "Data"},
            {"fieldname": "submission_name", "label": "ID Entrega", "fieldtype": "Data"},
            {"fieldname": "current_grade", "label": "Nota Actual", "fieldtype": "Float", "in_list_view": 1},
            {"fieldname": "requested_reason", "label": "Sustento del Estudiante", "fieldtype": "Long Text", "reqd": 1},
            {"fieldname": "student_evidence_files", "label": "Archivos Evidencia Estudiante", "fieldtype": "Long Text"},
            {"fieldname": "student_evidence_links", "label": "Enlaces Evidencia Estudiante", "fieldtype": "Small Text"},
            {"fieldname": "status", "label": "Estado", "fieldtype": "Select", "options": "Pendiente\nCorregida\nRatificada", "default": "Pendiente", "in_list_view": 1},
            {"fieldname": "reviewed_by", "label": "Revisado por", "fieldtype": "Link", "options": "User"},
            {"fieldname": "updated_grade", "label": "Nota Final Revisada", "fieldtype": "Float", "in_list_view": 1},
            {"fieldname": "teacher_response", "label": "Respuesta del Docente", "fieldtype": "Long Text"},
            {"fieldname": "teacher_evidence_files", "label": "Archivos Respuesta Docente", "fieldtype": "Long Text"},
            {"fieldname": "teacher_evidence_links", "label": "Enlaces Respuesta Docente", "fieldtype": "Small Text"},
            {"fieldname": "reviewed_at", "label": "Fecha de Revisión", "fieldtype": "Datetime"},
        ],
        "permissions": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Moderator", "read": 1, "write": 1, "create": 1, "delete": 1},
            {"role": "Course Creator", "read": 1, "write": 1, "create": 1},
            {"role": "LMS Student", "read": 1, "write": 1, "create": 1},
            {"role": "All", "read": 1, "write": 1, "create": 1},
        ],
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()


def _parse_files(raw):
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        val = json.loads(raw)
        return val if isinstance(val, list) else []
    except Exception:
        return []


@frappe.whitelist()
def submit_grade_review_request(
    course: str,
    evaluation_type: str = "Tarea",
    evaluation_reference: str = "",
    current_grade: float = 0,
    requested_reason: str = "",
    evidence_files: str | list | None = None,
    evidence_links: str = "",
    submission_doctype: str = "",
    submission_name: str = "",
):
    ensure_grade_review_doctype()
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("Debes iniciar sesión para solicitar una revisión de evaluación."))

    if not requested_reason or not str(requested_reason).strip():
        frappe.throw(_("Por favor ingresa el motivo o sustento de tu solicitud de revisión."))

    files_list = _parse_files(evidence_files)
    student_full_name = frappe.db.get_value("User", user, "full_name") or user

    doc = frappe.get_doc({
        "doctype": "LMS Grade Review Request",
        "course": course,
        "student": user,
        "student_name": student_full_name,
        "evaluation_type": evaluation_type or "Tarea",
        "evaluation_reference": evaluation_reference or "Evaluación del curso",
        "submission_doctype": submission_doctype or "",
        "submission_name": submission_name or "",
        "current_grade": flt(current_grade),
        "requested_reason": str(requested_reason).strip(),
        "student_evidence_files": json.dumps(files_list, ensure_ascii=False),
        "student_evidence_links": (evidence_links or "").strip(),
        "status": "Pendiente",
        "updated_grade": flt(current_grade),
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True, "name": doc.name}


@frappe.whitelist()
def get_grade_review_requests(course: str | None = None):
    ensure_grade_review_doctype()
    user = frappe.session.user
    if user == "Guest":
        return []

    roles = set(frappe.get_roles(user))
    is_staff = bool(roles.intersection({"System Manager", "Moderator", "Course Creator"}))

    filters = {}
    if course:
        resolved_course = course
        if not frappe.db.exists("LMS Course", course):
            by_slug = frappe.db.get_value("LMS Course", {"slug": course}, "name") if frappe.get_meta("LMS Course").has_field("slug") else None
            by_title = frappe.db.get_value("LMS Course", {"title": course}, "name")
            resolved_course = by_slug or by_title or course
        filters["course"] = resolved_course

    if not is_staff:
        # Verificar si es instructor de algún curso
        taught_courses = frappe.get_all(
            "Course Instructor",
            filters={"instructor": user},
            pluck="parent",
        ) if frappe.db.exists("DocType", "Course Instructor") else []

        if course and course in taught_courses:
            pass
        elif taught_courses and not course:
            filters["course"] = ["in", taught_courses]
        else:
            filters["student"] = user

    rows = frappe.get_all(
        "LMS Grade Review Request",
        filters=filters,
        fields=[
            "name",
            "course",
            "student",
            "student_name",
            "evaluation_type",
            "evaluation_reference",
            "submission_doctype",
            "submission_name",
            "current_grade",
            "requested_reason",
            "student_evidence_files",
            "student_evidence_links",
            "status",
            "reviewed_by",
            "updated_grade",
            "teacher_response",
            "teacher_evidence_files",
            "teacher_evidence_links",
            "reviewed_at",
            "creation",
        ],
        order_by="creation desc",
        limit_page_length=100,
        ignore_permissions=True,
    )

    course_titles = {}
    for r in rows:
        if r.course not in course_titles:
            course_titles[r.course] = frappe.db.get_value("LMS Course", r.course, "title") or r.course
        r["course_title"] = course_titles[r.course]
        r["student_files"] = _parse_files(r.student_evidence_files)
        r["teacher_files"] = _parse_files(r.teacher_evidence_files)
        r["reviewer_name"] = (
            frappe.db.get_value("User", r.reviewed_by, "full_name") if r.reviewed_by else ""
        )

    return rows


@frappe.whitelist()
def resolve_grade_review_request(
    request_name: str,
    decision: str = "Ratificada",
    updated_grade: float = 0,
    teacher_response: str = "",
    teacher_files: str | list | None = None,
    teacher_links: str = "",
):
    ensure_grade_review_doctype()
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("No autorizado."))

    if not teacher_response or not str(teacher_response).strip():
        frappe.throw(_("Debes redactar una respuesta por escrito para el estudiante."))

    doc = frappe.get_doc("LMS Grade Review Request", request_name)
    new_grade = flt(updated_grade)
    status = "Corregida" if decision == "Corregida" else "Ratificada"
    if status == "Ratificada":
        new_grade = flt(doc.current_grade)

    t_files = _parse_files(teacher_files)

    doc.status = status
    doc.reviewed_by = user
    doc.updated_grade = new_grade
    doc.teacher_response = str(teacher_response).strip()
    doc.teacher_evidence_files = json.dumps(t_files, ensure_ascii=False)
    doc.teacher_evidence_links = (teacher_links or "").strip()
    doc.reviewed_at = now_datetime()
    doc.save(ignore_permissions=True)

    # Sincronizar nota si se corrigió
    if status == "Corregida":
        # 1) Si apunta a una entrega específica
        if doc.submission_doctype and doc.submission_name and frappe.db.exists(doc.submission_doctype, doc.submission_name):
            meta = frappe.get_meta(doc.submission_doctype)
            for fn in ("grade", "marks", "score", "percentage"):
                if meta.has_field(fn):
                    frappe.db.set_value(doc.submission_doctype, doc.submission_name, fn, new_grade)
                    break

        # 2) Si corresponde a Nota Final / Acta en LMS Enrollment
        if doc.evaluation_type == "Nota Final / Acta":
            enr = frappe.db.get_value(
                "LMS Enrollment",
                {"course": doc.course, "member": doc.student},
                "name",
            )
            if enr:
                enr_meta = frappe.get_meta("LMS Enrollment")
                for fn in ("custom_final_grade", "final_grade", "grade"):
                    if enr_meta.has_field(fn):
                        frappe.db.set_value("LMS Enrollment", enr, fn, new_grade)
                        break

    frappe.db.commit()
    return {"ok": True, "name": doc.name, "status": status, "updated_grade": new_grade}


@frappe.whitelist()
def get_student_courses_for_review():
    user = frappe.session.user
    if not user or user == "Guest":
        return []
    enrolled = frappe.get_all(
        "LMS Enrollment",
        filters={"member": user},
        pluck="course",
        ignore_permissions=True,
    )
    filters = {"published": 1}
    if enrolled:
        courses = frappe.get_all(
            "LMS Course",
            filters={"name": ["in", list(set(enrolled))]},
            fields=["name", "title"],
            order_by="title asc",
            ignore_permissions=True,
        )
        if courses:
            return courses
    return frappe.get_all(
        "LMS Course",
        filters=filters,
        fields=["name", "title"],
        order_by="title asc",
        limit_page_length=50,
        ignore_permissions=True,
    )
