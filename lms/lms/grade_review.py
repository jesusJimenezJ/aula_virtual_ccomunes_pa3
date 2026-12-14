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
            {
                "role": "System Manager",
                "read": 1,
                "write": 1,
                "create": 1,
                "delete": 1,
            },
            {
                "role": "Moderator",
                "read": 1,
                "write": 1,
                "create": 1,
                "delete": 1,
            },
            {
                "role": "Course Creator",
                "read": 1,
                "write": 1,
                "create": 1,
            },
            {
                "role": "LMS Student",
                "read": 1,
                "write": 1,
                "create": 1,
                "if_owner": 1,
            },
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




def _resolve_review_course(course):
    if not course:
        return None

    if frappe.db.exists("LMS Course", course):
        return course

    meta = frappe.get_meta("LMS Course")

    if meta.has_field("slug"):
        result = frappe.db.get_value(
            "LMS Course", {"slug": course}, "name"
        )
        if result:
            return result

    return frappe.db.get_value(
        "LMS Course", {"title": course}, "name"
    )


def _is_global_review_admin(user):
    roles = set(frappe.get_roles(user))
    return (
        user == "Administrator"
        or bool(roles.intersection({"System Manager", "Moderator"}))
    )


def _get_instructor_courses(user):
    if not frappe.db.exists("DocType", "Course Instructor"):
        return set()

    return set(
        frappe.get_all(
            "Course Instructor",
            filters={
                "instructor": user,
                "parenttype": "LMS Course",
            },
            pluck="parent",
        )
    )


def _is_course_instructor(course, user):
    return bool(
        frappe.db.exists(
            "Course Instructor",
            {
                "parent": course,
                "parenttype": "LMS Course",
                "instructor": user,
            },
        )
    )


def _validate_review_grade(value):
    grade = flt(value)

    if grade < 0 or grade > 20:
        frappe.throw(_("La calificación debe estar entre 0 y 20."))

    return grade


def _get_review_submission(doctype, name, user, course):
    allowed = {
        "LMS Assignment Submission",
        "LMS Quiz Submission",
    }

    if doctype not in allowed or not name:
        frappe.throw(_("La evaluación seleccionada no es válida."))

    if not frappe.db.exists(doctype, name):
        frappe.throw(_("No se encontró la entrega de la evaluación."))

    submission = frappe.get_doc(doctype, name)

    if submission.member != user or submission.course != course:
        frappe.throw(
            _("La entrega no pertenece al estudiante ni al curso indicado.")
        )

    return submission




@frappe.whitelist()
def submit_grade_review_request(
    course: str,
    evaluation_type: str = "Tarea",
    evaluation_reference: str = "",
    current_grade: float | int = 0,
    requested_reason: str = "",
    evidence_files: str | list | None = None,
    evidence_links: str = "",
    submission_doctype: str = "",
    submission_name: str = "",
):
    ensure_grade_review_doctype()

    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw(_("Debes iniciar sesión para solicitar una revisión."))

    course = _resolve_review_course(course)
    if not course:
        frappe.throw(_("El curso indicado no existe."))

    enrolled = frappe.db.exists(
        "LMS Enrollment",
        {"member": user, "course": course},
    )
    if not enrolled:
        frappe.throw(_("No estás matriculado en este curso."))

    reason = str(requested_reason or "").strip()
    if len(reason) < 10:
        frappe.throw(_("El sustento debe tener al menos 10 caracteres."))

    if evaluation_type not in ("Tarea", "Cuestionario", "Nota Final / Acta"):
        frappe.throw(_("El tipo de evaluación no es válido."))

    grade = _validate_review_grade(current_grade)

    submission = None

    if evaluation_type in ("Tarea", "Cuestionario"):
        expected_doctype = (
            "LMS Assignment Submission"
            if evaluation_type == "Tarea"
            else "LMS Quiz Submission"
        )

        if submission_doctype != expected_doctype or not submission_name:
            frappe.throw(
                _("Debes seleccionar una entrega real de la evaluación.")
            )

        submission = _get_review_submission(
            expected_doctype, submission_name, user, course
        )

        if evaluation_type == "Tarea":
            actual_grade = flt(submission.grade)
        else:
            actual_grade = flt(submission.percentage) * 0.2

        if abs(actual_grade - grade) > 0.02:
            frappe.throw(
                _("La nota enviada no coincide con la calificación registrada.")
            )

        if evaluation_type == "Tarea":
            reference = submission.assignment_title or submission.assignment
        else:
            reference = submission.quiz_title or submission.quiz

    else:
        enrollment = frappe.get_doc(
            "LMS Enrollment",
            frappe.db.get_value(
                "LMS Enrollment",
                {"member": user, "course": course},
                "name",
            ),
        )

        if not frappe.get_meta("LMS Enrollment").has_field(
            "final_grade_vigesimal"
        ):
            frappe.throw(_("El curso no tiene configurada la nota final."))

        actual_grade = flt(enrollment.final_grade_vigesimal)

        if abs(actual_grade - grade) > 0.02:
            frappe.throw(
                _("La nota enviada no coincide con la nota final registrada.")
            )

        reference = "Nota Final / Acta"
        submission_doctype = ""
        submission_name = ""

    # Evitar solicitudes duplicadas pendientes para la misma evaluación.
    duplicate_filters = {
        "course": course,
        "student": user,
        "evaluation_type": evaluation_type,
        "status": "Pendiente",
    }

    if submission_name:
        duplicate_filters["submission_name"] = submission_name

    elif evaluation_type == "Nota Final / Acta":
        duplicate_filters["evaluation_reference"] = reference

    if frappe.db.exists("LMS Grade Review Request", duplicate_filters):
        frappe.throw(_("Ya tienes una solicitud pendiente para esta evaluación."))

    student_name = frappe.db.get_value("User", user, "full_name") or user

    doc = frappe.get_doc({
        "doctype": "LMS Grade Review Request",
        "course": course,
        "student": user,
        "student_name": student_name,
        "evaluation_type": evaluation_type,
        "evaluation_reference": evaluation_reference or reference,
        "submission_doctype": submission_doctype or "",
        "submission_name": submission_name or "",
        "current_grade": grade,
        "requested_reason": reason,
        "student_evidence_files": json.dumps(
            _parse_files(evidence_files), ensure_ascii=False
        ),
        "student_evidence_links": (evidence_links or "").strip(),
        "status": "Pendiente",
        "updated_grade": grade,
    })

    doc.insert(ignore_permissions=True)

    return {"ok": True, "name": doc.name}





@frappe.whitelist()
def get_grade_review_requests(course: str | None = None):
    ensure_grade_review_doctype()

    user = frappe.session.user
    if not user or user == "Guest":
        return []

    filters = {}

    if _is_global_review_admin(user):
        if course:
            resolved = _resolve_review_course(course)
            if not resolved:
                return []
            filters["course"] = resolved

    else:
        taught_courses = _get_instructor_courses(user)

        if course:
            resolved = _resolve_review_course(course)
            if not resolved:
                return []

            if resolved in taught_courses:
                filters["course"] = resolved
            else:
                filters["student"] = user
                filters["course"] = resolved

        elif taught_courses:
            filters["course"] = ["in", list(taught_courses)]

        else:
            filters["student"] = user

    rows = frappe.get_all(
        "LMS Grade Review Request",
        filters=filters,
        fields=[
            "name", "course", "student", "student_name",
            "evaluation_type", "evaluation_reference",
            "submission_doctype", "submission_name",
            "current_grade", "requested_reason",
            "student_evidence_files", "student_evidence_links",
            "status", "reviewed_by", "updated_grade",
            "teacher_response", "teacher_evidence_files",
            "teacher_evidence_links", "reviewed_at", "creation",
        ],
        order_by="creation desc",
        limit_page_length=100,
        ignore_permissions=True,
    )

    course_titles = {}

    for row in rows:
        if row.course not in course_titles:
            course_titles[row.course] = (
                frappe.db.get_value("LMS Course", row.course, "title")
                or row.course
            )

        row["course_title"] = course_titles[row.course]
        row["student_files"] = _parse_files(row.student_evidence_files)
        row["teacher_files"] = _parse_files(row.teacher_evidence_files)
        row["reviewer_name"] = (
            frappe.db.get_value("User", row.reviewed_by, "full_name")
            if row.reviewed_by else ""
        )

    return rows





@frappe.whitelist()
def resolve_grade_review_request(
    request_name: str,
    decision: str = "Ratificada",
    updated_grade: float | int = 0,
    teacher_response: str = "",
    teacher_files: str | list | None = None,
    teacher_links: str = "",
):
    ensure_grade_review_doctype()

    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw(_("No autorizado."))

    response = str(teacher_response or "").strip()
    if len(response) < 20:
        frappe.throw(
            _("La respuesta del docente debe tener al menos 20 caracteres.")
        )

    if decision not in ("Corregida", "Ratificada"):
        frappe.throw(_("La decisión seleccionada no es válida."))

    doc = frappe.get_doc("LMS Grade Review Request", request_name)

    if doc.status != "Pendiente":
        frappe.throw(_("Esta solicitud ya fue resuelta."))

    is_admin = _is_global_review_admin(user)
    is_instructor = _is_course_instructor(doc.course, user)

    if not is_admin and not is_instructor:
        frappe.throw(
            _("No tienes autorización para resolver solicitudes de este curso.")
        )

    new_grade = (
        _validate_review_grade(updated_grade)
        if decision == "Corregida"
        else flt(doc.current_grade)
    )

    # Aplicar la corrección en la evaluación original antes de cerrar
    # la solicitud. Si falla la validación, la solicitud sigue pendiente.
    if decision == "Corregida":

        if doc.evaluation_type == "Tarea":
            if (
                doc.submission_doctype != "LMS Assignment Submission"
                or not doc.submission_name
            ):
                frappe.throw(_("La solicitud no contiene una entrega válida."))

            submission = _get_review_submission(
                "LMS Assignment Submission",
                doc.submission_name,
                doc.student,
                doc.course,
            )

            from lms.lms.permissions import can_administer_assessment

            if not can_administer_assessment(
                "LMS Assignment",
                submission.assignment,
                user=user,
            ):
                frappe.throw(
                    _("No tienes permiso para calificar esta tarea.")
                )

            if user == submission.member:
                frappe.throw(
                    _("No puedes modificar la calificación de tu propia entrega.")
                )

            submission.grade = new_grade
            submission.grade_is_set = 1
            submission.evaluator = user
            submission.comments = response
            submission.save(ignore_permissions=True)

        elif doc.evaluation_type == "Cuestionario":
            frappe.throw(
                _(
                    "La corrección numérica de cuestionarios está bloqueada "
                    "hasta implementar la revisión individual de preguntas."
                )
            )

        elif doc.evaluation_type == "Nota Final / Acta":
            enrollment_name = frappe.db.get_value(
                "LMS Enrollment",
                {"course": doc.course, "member": doc.student},
                "name",
            )

            if not enrollment_name:
                frappe.throw(_("No se encontró la matrícula del estudiante."))

            enrollment = frappe.get_doc(
                "LMS Enrollment", enrollment_name
            )

            if not frappe.get_meta("LMS Enrollment").has_field(
                "final_grade_vigesimal"
            ):
                frappe.throw(_("No existe el campo de nota final vigesimal."))

            enrollment.final_grade_vigesimal = new_grade
            enrollment.save(ignore_permissions=True)

        else:
            frappe.throw(_("El tipo de evaluación no permite esta corrección."))

    doc.status = decision
    doc.reviewed_by = user
    doc.updated_grade = new_grade
    doc.teacher_response = response
    doc.teacher_evidence_files = json.dumps(
        _parse_files(teacher_files), ensure_ascii=False
    )
    doc.teacher_evidence_links = (teacher_links or "").strip()
    doc.reviewed_at = now_datetime()
    doc.save(ignore_permissions=True)

    return {
        "ok": True,
        "name": doc.name,
        "status": decision,
        "updated_grade": new_grade,
    }




@frappe.whitelist()
def get_student_courses_for_review():
    user = frappe.session.user

    if not user or user == "Guest":
        return []

    enrolled = frappe.get_all(
        "LMS Enrollment",
        filters={
            "member": user,
            "member_type": "Student",
        },
        pluck="course",
        ignore_permissions=True,
    )

    enrolled_courses = list(set(filter(None, enrolled)))

    if not enrolled_courses:
        return []

    return frappe.get_all(
        "LMS Course",
        filters={
            "name": ["in", enrolled_courses],
        },
        fields=["name", "title"],
        order_by="title asc",
        ignore_permissions=True,
    )
