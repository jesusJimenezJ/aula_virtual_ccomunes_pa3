import frappe
from frappe.utils import nowdate

from lms.lms.test_helpers import BaseTestUtils


class TestCourseAttendanceScope(BaseTestUtils):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        token = frappe.generate_hash(length=8)

        cls.moderator = cls._create_user(
            f"attendance-mod-{token}@example.com",
            "Attendance",
            "Moderator",
            ["Moderator"],
        )
        cls.author = cls._create_user(
            f"attendance-author-{token}@example.com",
            "Attendance",
            "Author",
            ["Course Creator"],
        )
        cls.outsider = cls._create_user(
            f"attendance-outsider-{token}@example.com",
            "Attendance",
            "Outsider",
            ["Course Creator"],
        )
        cls.student = cls._create_user(
            f"attendance-student-{token}@example.com",
            "Attendance",
            "Student",
            ["LMS Student"],
        )
        cls.other_student = cls._create_user(
            f"attendance-other-{token}@example.com",
            "Attendance",
            "Other Student",
            ["LMS Student"],
        )

        cls.author_course = cls._create_course(
            title=f"Attendance Author Course {token}",
            instructor=cls.author.name,
        )
        cls.outsider_course = cls._create_course(
            title=f"Attendance Outsider Course {token}",
            instructor=cls.outsider.name,
        )

        cls._create_enrollment(cls.student.name, cls.author_course.name)

    def _as(self, user, callback):
        frappe.set_user(user)
        try:
            return callback()
        finally:
            frappe.set_user("Administrator")

    def _new_session(self, course, title, records=None):
        def create():
            session = frappe.new_doc("Course Attendance Session")
            session.course = course
            session.session_title = title
            session.session_date = nowdate()

            attendance_records = records
            if attendance_records is None:
                attendance_records = [{
                    "student": self.student.name,
                    "status": "Presente",
                }]

            for record in attendance_records:
                session.append("records", record)

            session.insert(ignore_permissions=True)
            return session

        return self._as(
            self.author.name if course == self.author_course.name else self.outsider.name,
            create,
        )

    def _create_author_session(self, title, records=None):
        return self._new_session(self.author_course.name, title, records)

    def test_author_can_create_and_list_own_attendance_sessions(self):
        session = self._create_author_session(
            f"Author Session {frappe.generate_hash(length=6)}"
        )

        def check():
            listed = frappe.get_list(
                "Course Attendance Session",
                pluck="name",
                limit_page_length=0,
            )
            self.assertIn(session.name, listed)
            self.assertTrue(
                frappe.has_permission(
                    "Course Attendance Session", "read", doc=session
                )
            )

        self._as(self.author.name, check)

    def test_outsider_cannot_list_or_read_another_authors_session(self):
        session = self._create_author_session(
            f"Private Session {frappe.generate_hash(length=6)}"
        )

        def check():
            listed = frappe.get_list(
                "Course Attendance Session",
                pluck="name",
                limit_page_length=0,
            )
            self.assertNotIn(session.name, listed)
            self.assertFalse(
                frappe.has_permission(
                    "Course Attendance Session", "read", doc=session
                )
            )

        self._as(self.outsider.name, check)

    def test_outsider_cannot_create_session_for_another_course(self):
        def attempt():
            session = frappe.new_doc("Course Attendance Session")
            session.course = self.author_course.name
            session.session_title = f"Unauthorized {frappe.generate_hash(length=6)}"
            session.session_date = nowdate()
            session.insert()

        with self.assertRaises(frappe.PermissionError):
            self._as(self.outsider.name, attempt)

    def test_moderator_can_manage_attendance_sessions(self):
        session = self._create_author_session(
            f"Moderator Session {frappe.generate_hash(length=6)}"
        )

        def check():
            self.assertTrue(
                frappe.has_permission(
                    "Course Attendance Session", "read", doc=session
                )
            )
            self.assertTrue(
                frappe.has_permission(
                    "Course Attendance Session", "write", doc=session
                )
            )

        self._as(self.moderator.name, check)

    def test_enrolled_student_is_accepted_and_name_is_populated(self):
        session = self._create_author_session(
            f"Enrolled Student {frappe.generate_hash(length=6)}",
            [{
                "student": self.student.name,
                "status": "Presente",
            }],
        )

        self.assertEqual(len(session.records), 1)
        self.assertEqual(
            session.records[0].student_name,
            frappe.db.get_value("User", self.student.name, "full_name"),
        )

    def test_non_enrolled_student_is_rejected(self):
        with self.assertRaises(frappe.ValidationError):
            self._create_author_session(
                f"Non Enrolled {frappe.generate_hash(length=6)}",
                [{
                    "student": self.other_student.name,
                    "status": "Presente",
                }],
            )

    def test_invalid_attendance_status_is_rejected(self):
        with self.assertRaises(frappe.ValidationError):
            self._create_author_session(
                f"Invalid Status {frappe.generate_hash(length=6)}",
                [{
                    "student": self.student.name,
                    "status": "Desconocido",
                }],
            )

    def test_duplicate_student_in_same_session_is_rejected(self):
        with self.assertRaises(frappe.ValidationError):
            self._create_author_session(
                f"Duplicate Student {frappe.generate_hash(length=6)}",
                [
                    {
                        "student": self.student.name,
                        "status": "Presente",
                    },
                    {
                        "student": self.student.name,
                        "status": "Tardanza",
                    },
                ],
            )

    def test_duplicate_course_date_and_title_are_rejected(self):
        title = f"Duplicate Session {frappe.generate_hash(length=6)}"
        self._create_author_session(title)

        with self.assertRaises(frappe.ValidationError):
            self._create_author_session(title)

    def test_session_identity_cannot_be_changed_after_creation(self):
        session = self._create_author_session(
            f"Immutable Session {frappe.generate_hash(length=6)}"
        )

        def change():
            doc = frappe.get_doc("Course Attendance Session", session.name)
            doc.session_title = "Modified title"
            doc.save(ignore_permissions=True)

        with self.assertRaises(frappe.CannotChangeConstantError):
            self._as(self.author.name, change)

    def test_foreign_attendance_row_cannot_be_moved_between_sessions(self):
        source = self._create_author_session(
            f"Source Session {frappe.generate_hash(length=6)}",
            [{
                "student": self.student.name,
                "status": "Presente",
            }],
        )
        destination = self._create_author_session(
            f"Destination Session {frappe.generate_hash(length=6)}"
        )

        foreign_row_name = source.records[0].name

        def attempt_move():
            doc = frappe.get_doc("Course Attendance Session", destination.name)
            doc.append(
                "records",
                {
                    "doctype": "Course Attendance Record",
                    "name": foreign_row_name,
                    "student": self.student.name,
                    "status": "Presente",
                },
            )
            doc.save(ignore_permissions=True)

        with self.assertRaises(frappe.PermissionError):
            self._as(self.author.name, attempt_move)

        self.assertEqual(
            frappe.db.get_value(
                "Course Attendance Record", foreign_row_name, "parent"
            ),
            source.name,
        )
