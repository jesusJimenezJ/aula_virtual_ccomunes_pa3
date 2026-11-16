# Copyright (c) 2026
# HU-05: Academic attendance sessions.

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from lms.lms.permissions import can_author_course


class CourseAttendanceSession(Document):
    def validate(self):
        self.validate_course()
        self.validate_author()
        self.validate_identity_unchanged()
        self.validate_child_row_ownership()
        self.validate_unique_session()
        self.validate_records()

    def validate_course(self):
        if not self.course or not frappe.db.exists("LMS Course", self.course):
            frappe.throw(_("The selected course does not exist."))

        if not self.session_title or not self.session_title.strip():
            frappe.throw(_("Session title is required."))

        self.session_title = self.session_title.strip()

        if not self.session_date:
            frappe.throw(_("Session date is required."))

        self.session_date = getdate(self.session_date)

    def validate_author(self):
        if not can_author_course(self.course):
            frappe.throw(
                _("You are not authorized to manage attendance for this course."),
                frappe.PermissionError,
            )

    def validate_identity_unchanged(self):
        if self.is_new():
            return

        stored = frappe.db.get_value(
            self.doctype,
            self.name,
            ["course", "session_date", "session_title"],
            as_dict=True,
        )
        if not stored:
            return

        fields = ("course", "session_date", "session_title")
        for field in fields:
            old_value = stored.get(field)
            new_value = self.get(field)
            if str(old_value or "") != str(new_value or ""):
                frappe.throw(
                    _("{0} cannot be changed after the session is created.").format(
                        self.meta.get_label(field)
                    ),
                    frappe.CannotChangeConstantError,
                )

    def validate_unique_session(self):
        # Serialize session creation for the same course.
        frappe.db.get_value("LMS Course", self.course, "name", for_update=True)

        filters = {
            "course": self.course,
            "session_date": self.session_date,
            "session_title": self.session_title,
        }
        if self.name:
            filters["name"] = ["!=", self.name]

        existing = frappe.db.exists("Course Attendance Session", filters)
        if existing:
            frappe.throw(
                _("A session with this course, date and title already exists.")
            )

    def validate_child_row_ownership(self):
        """Prevent attendance rows from being moved between sessions."""
        for row in self.records:
            if not row.name:
                continue

            stored = frappe.db.get_value(
                "Course Attendance Record",
                row.name,
                ["parent", "parenttype", "parentfield"],
                as_dict=True,
            )

            if not stored:
                continue

            if (
                stored.parent != self.name
                or stored.parenttype != self.doctype
                or stored.parentfield != "records"
            ):
                frappe.throw(
                    _("An attendance record cannot be moved from another session."),
                    frappe.PermissionError,
                )

    def validate_records(self):
        from lms.lms.doctype.course_attendance_record.course_attendance_record import (
            validate_attendance_record,
        )

        seen_students = set()

        for row in self.records:
            validate_attendance_record(row, self.course)

            if row.student in seen_students:
                frappe.throw(
                    _("Student {0} appears more than once in this session.").format(
                        row.student
                    )
                )
            seen_students.add(row.student)


def attendance_session_query_conditions(user=None):
    """Limit attendance-session lists to assigned course authors."""
    from lms.lms.permissions import _render, _taught, is_site_administrator

    user = user or frappe.session.user
    roles = frappe.get_roles(user)

    if is_site_administrator(user) or "Moderator" in roles:
        return ""

    attendance_session = frappe.qb.DocType("Course Attendance Session")
    authored_courses = _taught("LMS Course", user)
    return _render(attendance_session.course.isin(authored_courses))


def attendance_session_has_permission(doc, ptype="read", user=None):
    """Authorize attendance access only for the course's authors."""
    from lms.lms.permissions import can_author_course, is_site_administrator

    user = user or frappe.session.user
    roles = frappe.get_roles(user)

    if is_site_administrator(user) or "Moderator" in roles:
        return True

    course = doc.get("course")

    # Let users with the DocType's base create permission open a blank form.
    # The controller still enforces course authorship before saving.
    if not course:
        return bool(doc.is_new() and ptype == "create")

    if not can_author_course(course, user=user):
        return False

    if not doc.is_new():
        stored_course = frappe.db.get_value(
            "Course Attendance Session", doc.name, "course"
        )
        if stored_course and not can_author_course(stored_course, user=user):
            return False

    return True
