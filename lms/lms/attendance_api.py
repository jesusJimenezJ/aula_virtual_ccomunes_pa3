"""API endpoints for HU-05 academic attendance management."""

import frappe
from frappe import _
from frappe.utils import getdate

from lms.lms.permissions import can_author_course
from lms.lms.doctype.course_attendance_record.course_attendance_record import (
    ATTENDANCE_STATUSES,
)


def _require_course_author(course: str) -> None:
    if not frappe.db.exists("LMS Course", course):
        frappe.throw(_("The selected course does not exist."))

    if not can_author_course(course):
        frappe.throw(
            _("You are not authorized to manage attendance for this course."),
            frappe.PermissionError,
        )


def _parse_records(records: list | str) -> list:
    if isinstance(records, str):
        records = frappe.parse_json(records)

    if not isinstance(records, list):
        frappe.throw(_("Attendance records must be a list."))

    for record in records:
        if not isinstance(record, dict):
            frappe.throw(_("Each attendance record must be an object."))

        if not record.get("student"):
            frappe.throw(_("Student is required."))

        if record.get("status") not in ATTENDANCE_STATUSES:
            frappe.throw(_("Invalid attendance status."))

        allowed = {"student", "status", "remarks"}
        if set(record) - allowed:
            frappe.throw(_("Attendance records contain unsupported fields."))

    students = [record["student"] for record in records]
    if len(students) != len(set(students)):
        frappe.throw(_("A student can only appear once in an attendance request."))

    return records


def _validate_date_range(start_date: str | None, end_date: str | None):
    start = getdate(start_date) if start_date else None
    end = getdate(end_date) if end_date else None

    if start and end and start > end:
        frappe.throw(_("The start date cannot be later than the end date."))

    return start, end


@frappe.whitelist()
def get_attendance_courses() -> list:
    """Return only courses the current user is authorized to manage."""
    courses = frappe.get_all(
        "LMS Course",
        fields=["name", "title"],
        order_by="title asc",
    )

    return [
        {
            "name": course.name,
            "title": course.title or course.name,
        }
        for course in courses
        if can_author_course(course.name)
    ]


@frappe.whitelist()
def get_course_students(course: str) -> list:
    """Return students enrolled in a course managed by the current user."""
    _require_course_author(course)

    enrollments = frappe.get_all(
        "LMS Enrollment",
        filters={"course": course, "member_type": "Student"},
        fields=["member", "member_name"],
        order_by="member_name asc",
    )

    students = []
    for enrollment in enrollments:
        user = frappe.db.get_value(
            "User",
            enrollment.member,
            ["name", "full_name", "email", "user_image"],
            as_dict=True,
        )
        if user:
            students.append(
                {
                    "name": user.name,
                    "full_name": user.full_name or enrollment.member_name or user.name,
                    "email": user.email,
                    "user_image": user.user_image,
                }
            )

    return students


@frappe.whitelist()
def create_attendance_session(
    course: str,
    session_title: str,
    session_date: str,
    records: list | str,
) -> dict:
    """Create an attendance session and its initial student records."""
    _require_course_author(course)
    parsed_records = _parse_records(records)

    doc = frappe.get_doc(
        {
            "doctype": "Course Attendance Session",
            "course": course,
            "session_title": session_title,
            "session_date": session_date,
            "records": [
                {
                    "student": row["student"],
                    "status": row["status"],
                    "remarks": row.get("remarks", ""),
                }
                for row in parsed_records
            ],
        }
    )
    doc.insert()

    return {
        "name": doc.name,
        "course": doc.course,
        "session_title": doc.session_title,
        "session_date": str(doc.session_date),
        "records": [row.as_dict() for row in doc.records],
    }


@frappe.whitelist()
def get_attendance_sessions(
    course: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list:
    """List attendance sessions for an authored course."""
    _require_course_author(course)
    start, end = _validate_date_range(start_date, end_date)

    filters = {"course": course}
    if start:
        filters["session_date"] = [">=", start]
    if end:
        if "session_date" in filters:
            filters["session_date"] = ["between", [start, end]]
        else:
            filters["session_date"] = ["<=", end]

    sessions = frappe.get_all(
        "Course Attendance Session",
        filters=filters,
        fields=["name", "course", "session_title", "session_date", "owner", "creation"],
        order_by="session_date desc, creation desc",
    )

    for session in sessions:
        session["record_count"] = frappe.db.count(
            "Course Attendance Record",
            {"parent": session.name, "parenttype": "Course Attendance Session"},
        )
        session["session_date"] = str(session.session_date)

    return sessions


@frappe.whitelist()
def get_attendance_session(session: str) -> dict:
    """Return one attendance session and its student records."""
    doc = frappe.get_doc("Course Attendance Session", session)
    _require_course_author(doc.course)

    return {
        "name": doc.name,
        "course": doc.course,
        "session_title": doc.session_title,
        "session_date": str(doc.session_date),
        "records": [
            {
                "name": row.name,
                "student": row.student,
                "student_name": row.student_name,
                "status": row.status,
                "remarks": row.remarks,
            }
            for row in doc.records
        ],
    }


@frappe.whitelist()
def update_attendance_records(session: str, records: list | str) -> dict:
    """Update selected rows or append enrolled students; never move/delete rows."""
    doc = frappe.get_doc("Course Attendance Session", session)
    _require_course_author(doc.course)
    parsed_records = _parse_records(records)

    rows_by_student = {row.student: row for row in doc.records}
    updated = 0
    added = 0

    for item in parsed_records:
        row = rows_by_student.get(item["student"])

        if row:
            row.status = item["status"]
            row.remarks = item.get("remarks", "")
            updated += 1
        else:
            doc.append(
                "records",
                {
                    "student": item["student"],
                    "status": item["status"],
                    "remarks": item.get("remarks", ""),
                },
            )
            added += 1

    doc.save()

    return {
        "name": doc.name,
        "updated": updated,
        "added": added,
        "total_records": len(doc.records),
    }


@frappe.whitelist()
def get_attendance_report(
    course: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    """Return attendance totals and individual percentages for enrolled students."""
    _require_course_author(course)
    start, end = _validate_date_range(start_date, end_date)

    filters = {"course": course}
    if start and end:
        filters["session_date"] = ["between", [start, end]]
    elif start:
        filters["session_date"] = [">=", start]
    elif end:
        filters["session_date"] = ["<=", end]

    sessions = frappe.get_all(
        "Course Attendance Session",
        filters=filters,
        fields=["name", "session_title", "session_date"],
        order_by="session_date asc",
    )
    session_names = [session.name for session in sessions]

    totals = {status: 0 for status in ATTENDANCE_STATUSES}

    # Start with every enrolled student, including those without records.
    students = {}
    for enrolled in get_course_students(course):
        students[enrolled["name"]] = {
            "student": enrolled["name"],
            "student_name": enrolled["full_name"],
            "total": 0,
            "valid_sessions": 0,
            "percentage": None,
            **{status: 0 for status in ATTENDANCE_STATUSES},
        }

    if session_names:
        records = frappe.get_all(
            "Course Attendance Record",
            filters={
                "parent": ["in", session_names],
                "parenttype": "Course Attendance Session",
                "parentfield": "records",
            },
            fields=["student", "student_name", "status", "parent"],
            order_by="student_name asc",
        )

        for record in records:
            totals[record.status] = totals.get(record.status, 0) + 1

            student = students.setdefault(
                record.student,
                {
                    "student": record.student,
                    "student_name": record.student_name,
                    "total": 0,
                    "valid_sessions": 0,
                    "percentage": None,
                    **{status: 0 for status in ATTENDANCE_STATUSES},
                },
            )

            student["total"] += 1
            student[record.status] += 1

    for student in students.values():
        valid_sessions = (
            student["Presente"]
            + student["Tardanza"]
            + student["Ausente"]
        )
        student["valid_sessions"] = valid_sessions

        if valid_sessions:
            score = student["Presente"] + (student["Tardanza"] * 0.5)
            student["percentage"] = round(
                (score / valid_sessions) * 100,
                2,
            )

    return {
        "course": course,
        "session_count": len(sessions),
        "record_count": sum(totals.values()),
        "totals": totals,
        "students": list(students.values()),
        "sessions": [
            {
                "name": row.name,
                "session_title": row.session_title,
                "session_date": str(row.session_date),
            }
            for row in sessions
        ],
    }
