# Copyright (c) 2026
# HU-05: Individual academic attendance record.

import frappe
from frappe import _
from frappe.model.document import Document


ATTENDANCE_STATUSES = ("Presente", "Tardanza", "Ausente", "Justificado")


class CourseAttendanceRecord(Document):
    def validate(self):
        parent_course = frappe.db.get_value(
            "Course Attendance Session", self.parent, "course"
        )
        if not parent_course:
            frappe.throw(_("The attendance session does not exist."))

        validate_attendance_record(self, parent_course)


def validate_attendance_record(record, course):
    if record.status not in ATTENDANCE_STATUSES:
        frappe.throw(_("Invalid attendance status."))

    if not record.student:
        frappe.throw(_("Student is required."))

    if not frappe.db.exists("User", record.student):
        frappe.throw(_("The selected student does not exist."))

    enrolled = frappe.db.exists(
        "LMS Enrollment",
        {
            "course": course,
            "member": record.student,
            "member_type": "Student",
        },
    )
    if not enrolled:
        frappe.throw(
            _("User {0} is not enrolled as a student in this course.").format(
                record.student
            )
        )

    # Never trust a name submitted by the browser.
    record.student_name = (
        frappe.db.get_value("User", record.student, "full_name") or record.student
    )

    if record.remarks:
        record.remarks = record.remarks.strip()
