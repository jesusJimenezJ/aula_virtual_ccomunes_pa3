"""Integration tests for HU-05 attendance API."""

import frappe
from frappe.utils import add_days, nowdate

from lms.lms.attendance_api import (
    create_attendance_session,
    get_attendance_report,
    get_attendance_session,
    get_attendance_sessions,
    get_course_students,
    update_attendance_records,
)
from lms.lms.test_helpers import BaseTestUtils


class TestAttendanceAPI(BaseTestUtils):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        suffix = frappe.generate_hash(length=8)
        cls.instructor = cls._create_user(
            f"attendance.teacher.{suffix}@example.com",
            "Attendance",
            "Teacher",
            ["Course Creator"],
        )
        cls.student = cls._create_user(
            f"attendance.student.{suffix}@example.com",
            "Attendance",
            "Student",
            ["LMS Student"],
        )
        cls.other_student = cls._create_user(
            f"attendance.other.{suffix}@example.com",
            "Attendance",
            "Other",
            ["LMS Student"],
        )
        cls.outsider = cls._create_user(
            f"attendance.outsider.{suffix}@example.com",
            "Attendance",
            "Outsider",
            ["Course Creator"],
        )

        cls.course = cls._create_course(
            title=f"Attendance API Course {suffix}",
            instructor=cls.instructor.name,
        )
        cls._create_enrollment(cls.student.name, cls.course.name)
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def _create_session(self, title=None, date=None):
        frappe.set_user(self.instructor.name)
        return create_attendance_session(
            self.course.name,
            title or f"Session {frappe.generate_hash(length=6)}",
            date or nowdate(),
            [
                {
                    "student": self.student.name,
                    "status": "Presente",
                    "remarks": "",
                }
            ],
        )

    def test_author_gets_enrolled_students_only(self):
        frappe.set_user(self.instructor.name)

        students = get_course_students(self.course.name)

        self.assertEqual([row["name"] for row in students], [self.student.name])

    def test_outsider_cannot_list_course_students(self):
        frappe.set_user(self.outsider.name)

        with self.assertRaises(frappe.PermissionError):
            get_course_students(self.course.name)

    def test_author_can_create_and_read_session(self):
        created = self._create_session()

        self.assertTrue(created["name"])
        self.assertEqual(len(created["records"]), 1)

        detail = get_attendance_session(created["name"])
        self.assertEqual(detail["course"], self.course.name)
        self.assertEqual(detail["records"][0]["student"], self.student.name)

    def test_outsider_cannot_create_session(self):
        frappe.set_user(self.outsider.name)

        with self.assertRaises(frappe.PermissionError):
            create_attendance_session(
                self.course.name,
                "Unauthorized session",
                nowdate(),
                [{"student": self.student.name, "status": "Presente"}],
            )

    def test_session_list_respects_date_range(self):
        today = nowdate()
        yesterday = add_days(today, -1)

        self._create_session("Yesterday session", yesterday)
        self._create_session("Today session", today)

        frappe.set_user(self.instructor.name)
        result = get_attendance_sessions(
            self.course.name,
            start_date=today,
            end_date=today,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["session_title"], "Today session")

    def test_update_changes_existing_record_and_adds_enrolled_student(self):
        created = self._create_session()
        frappe.set_user("Administrator")
        self._create_enrollment(self.other_student.name, self.course.name)

        frappe.set_user(self.instructor.name)
        result = update_attendance_records(
            created["name"],
            [
                {
                    "student": self.student.name,
                    "status": "Tardanza",
                    "remarks": "Llegó tarde",
                },
                {
                    "student": self.other_student.name,
                    "status": "Justificado",
                    "remarks": "Justificación recibida",
                },
            ],
        )

        self.assertEqual(result["updated"], 1)
        self.assertEqual(result["added"], 1)
        self.assertEqual(result["total_records"], 2)

        detail = get_attendance_session(created["name"])
        statuses = {row["student"]: row["status"] for row in detail["records"]}
        self.assertEqual(statuses[self.student.name], "Tardanza")
        self.assertEqual(statuses[self.other_student.name], "Justificado")

    def test_update_rejects_non_enrolled_student(self):
        created = self._create_session()
        frappe.set_user(self.instructor.name)

        with self.assertRaises(frappe.ValidationError):
            update_attendance_records(
                created["name"],
                [{"student": self.other_student.name, "status": "Presente"}],
            )

    def test_invalid_status_is_rejected(self):
        frappe.set_user(self.instructor.name)

        with self.assertRaises(frappe.ValidationError):
            create_attendance_session(
                self.course.name,
                "Invalid status session",
                nowdate(),
                [{"student": self.student.name, "status": "Pendiente"}],
            )

    def test_report_returns_status_totals(self):
        self._create_session("Report session")

        frappe.set_user(self.instructor.name)
        report = get_attendance_report(self.course.name)

        self.assertEqual(report["session_count"], 1)
        self.assertEqual(report["record_count"], 1)
        self.assertEqual(report["totals"]["Presente"], 1)
        self.assertEqual(len(report["students"]), 1)
        self.assertEqual(report["students"][0]["valid_sessions"], 1)
        self.assertEqual(report["students"][0]["percentage"], 100.0)

    def test_report_includes_enrolled_students_without_records(self):
        frappe.set_user("Administrator")
        self._create_enrollment(self.other_student.name, self.course.name)

        frappe.set_user(self.instructor.name)
        report = get_attendance_report(self.course.name)

        students = {
            row["student"]: row
            for row in report["students"]
        }

        self.assertIn(self.student.name, students)
        self.assertIn(self.other_student.name, students)
        self.assertIsNone(students[self.student.name]["percentage"])
        self.assertIsNone(students[self.other_student.name]["percentage"])
        self.assertEqual(students[self.other_student.name]["valid_sessions"], 0)

    def test_report_percentage_weights_lateness_and_excludes_justified(self):
        self._create_session("Present session")

        frappe.set_user(self.instructor.name)
        create_attendance_session(
            self.course.name,
            "Late session",
            nowdate(),
            [{"student": self.student.name, "status": "Tardanza"}],
        )
        create_attendance_session(
            self.course.name,
            "Absent session",
            nowdate(),
            [{"student": self.student.name, "status": "Ausente"}],
        )
        create_attendance_session(
            self.course.name,
            "Justified session",
            nowdate(),
            [{"student": self.student.name, "status": "Justificado"}],
        )

        report = get_attendance_report(self.course.name)
        student = next(
            row for row in report["students"]
            if row["student"] == self.student.name
        )

        self.assertEqual(student["valid_sessions"], 3)
        self.assertEqual(student["percentage"], 50.0)
        self.assertEqual(student["Justificado"], 1)

    def test_report_respects_date_range(self):
        today = nowdate()
        yesterday = add_days(today, -1)

        self._create_session("Old report session", yesterday)
        self._create_session("Current report session", today)

        frappe.set_user(self.instructor.name)
        report = get_attendance_report(
            self.course.name,
            start_date=today,
            end_date=today,
        )

        self.assertEqual(report["session_count"], 1)
        self.assertEqual(
            report["sessions"][0]["session_title"],
            "Current report session",
        )

    def test_invalid_report_date_range_is_rejected(self):
        frappe.set_user(self.instructor.name)

        with self.assertRaises(frappe.ValidationError):
            get_attendance_report(
                self.course.name,
                start_date=add_days(nowdate(), 1),
                end_date=nowdate(),
            )


    def test_outsider_cannot_read_another_authors_session(self):
        created = self._create_session()
        frappe.set_user(self.outsider.name)

        with self.assertRaises(frappe.PermissionError):
            get_attendance_session(created["name"])

    def test_outsider_cannot_update_another_authors_session(self):
        created = self._create_session()
        frappe.set_user(self.outsider.name)

        with self.assertRaises(frappe.PermissionError):
            update_attendance_records(
                created["name"],
                [{"student": self.student.name, "status": "Ausente"}],
            )

    def test_moderator_can_read_and_update_attendance(self):
        created = self._create_session()

        # User creation requires Administrator permissions.
        frappe.set_user("Administrator")
        moderator = self._create_user(
            f"attendance.moderator.{frappe.generate_hash(length=8)}@example.com",
            "Attendance",
            "Moderator",
            ["Moderator"],
        )
        frappe.set_user(moderator.name)

        detail = get_attendance_session(created["name"])
        self.assertEqual(detail["course"], self.course.name)

        result = update_attendance_records(
            created["name"],
            [{"student": self.student.name, "status": "Justificado"}],
        )
        self.assertEqual(result["updated"], 1)

        updated = get_attendance_session(created["name"])
        self.assertEqual(updated["records"][0]["status"], "Justificado")
