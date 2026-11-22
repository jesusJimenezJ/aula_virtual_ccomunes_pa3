import frappe

from lms.lms.test_helpers import BaseTestUtils


class TestAssignmentSelfGrading(BaseTestUtils):
    """A student must not be able to grade their own assignment submission."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        hash = frappe.generate_hash(length=6)
        cls.student = cls._create_user(f"astud-{hash}@example.com", "Ann", "Student", ["LMS Student"])
        cls.evaluator = cls._create_user(f"aeval-{hash}@example.com", "Eve", "Aluator", ["Batch Evaluator"])
        cls.instructor = cls._create_user(f"ainstr-{hash}@example.com","Ian","Instructor", ["Course Creator"])
        cls.bystander_evaluator = cls._create_user(
            f"bystander-eval-{hash}@example.com",
            "Ben",
            "Bystander",
            ["Batch Evaluator"],
        )
        cls.other_student = cls._create_user(
            f"other-stud-{hash}@example.com",
            "Olivia",
            "Student",
            ["LMS Student"],
        )
        cls.other_instructor = cls._create_user(
            f"other-instr-{hash}@example.com",
            "Iris",
            "OtherInstructor",
            ["Course Creator"],
        )
        cls.assignment = cls._create_assignment(title=f"Grade Assignment {hash}")
        cls.other_assignment = cls._create_assignment(title=f"Other Assignment {hash}")

        # assessment_submission_has_permission requires an evaluator to be tagged on
        # a batch that actually runs this assignment; a bystander role grants nothing.
        course = cls._create_course(title=f"Grade Course {hash}", instructor=cls.instructor.email,)
        cls.other_course = cls._create_course(
            title=f"Other Grade Course {hash}",
            instructor=cls.other_instructor.email,
        )
        cls.lesson = cls._place_in_lesson(
            course.name,
            "LMS Assignment",
            cls.assignment.name,
        )
        cls._create_evaluator(cls.evaluator.email)
        batch = cls._create_batch(
            course.name,
            title=f"Grade Batch {hash}",
            instructor=cls.instructor.email,
            evaluator=cls.evaluator.email,
        )
        batch.append(
            "assessment", {"assessment_type": "LMS Assignment", "assessment_name": cls.assignment.name}
        )
        batch.save()

    def _make_submission(self, user, status="Not Graded", grade=None, grade_is_set=0):
        frappe.session.user = user
        try:
            doc = frappe.get_doc(
                {
                    "doctype": "LMS Assignment Submission",
                    "assignment": self.assignment.name,
                    "lesson": self.lesson.name,
                    "member": user,
                    "answer": "my submission text",
                    "status": status,
                    "grade": grade,
                    "grade_is_set": grade_is_set,
                }
            )
            doc.insert()
            return doc.name
        finally:
            frappe.session.user = "Administrator"

    def test_student_cannot_pass_own_submission_on_create(self):
        name = self._make_submission(self.student.email, status="Pass")
        self.assertEqual(frappe.db.get_value("LMS Assignment Submission", name, "status"), "Not Graded")

    def test_student_cannot_grade_own_submission_on_update(self):
        name = self._make_submission(self.student.email)
        frappe.session.user = self.student.email
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.status = "Pass"
            doc.comments = "grading myself"
            doc.grade = 18
            doc.grade_is_set = 1
            with self.assertRaises(frappe.PermissionError):
                doc.save()
        finally:
            frappe.session.user = "Administrator"
        self.assertEqual(frappe.db.get_value("LMS Assignment Submission", name, "status"), "Not Graded")
        self.assertFalse(
            frappe.db.get_value("LMS Assignment Submission", name, "grade_is_set")
        )

    def test_student_cannot_set_grade_on_create(self):
        name = self._make_submission(
            self.student.email, grade=18, grade_is_set=1
        )
        self.assertFalse(
            frappe.db.get_value("LMS Assignment Submission", name, "grade_is_set")
        )

    def test_evaluator_can_save_valid_grades(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.evaluator.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.grade_is_set = 1

            for grade in (0, 20, 15.75):
                doc.grade = grade
                doc.save()
                self.assertAlmostEqual(
                    float(frappe.db.get_value(
                        "LMS Assignment Submission", name, "grade"
                    )),
                    grade,
                )
        finally:
            frappe.set_user("Administrator")

    def test_evaluator_cannot_save_invalid_grades(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.evaluator.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.grade_is_set = 1

            invalid_grades = (-1, 20.01, float("nan"), float("inf"), "abc")

            for grade in invalid_grades:
                with self.subTest(grade=grade):
                    doc.grade = grade
                    with self.assertRaises(frappe.ValidationError):
                        doc.save()

        finally:
            frappe.set_user("Administrator")

    def test_evaluator_can_grade_submission(self):
        name = self._make_submission(self.student.email)
        frappe.session.user = self.evaluator.email
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.grade = 18
            doc.grade_is_set = 1
            doc.save()
        finally:
            frappe.session.user = "Administrator"
        self.assertEqual(frappe.db.get_value("LMS Assignment Submission", name, "status"), "Pass")
        self.assertEqual(
            float(frappe.db.get_value("LMS Assignment Submission", name, "grade")),
            18.0,
        )
    def test_assigned_course_instructor_can_grade_submission(self):
            name = self._make_submission(self.student.email)

            frappe.set_user(self.instructor.email)
            try:
                doc = frappe.get_doc("LMS Assignment Submission", name)
                doc.grade = 18
                doc.grade_is_set = 1
                doc.comments = "Evaluación realizada por el instructor."
                doc.save()
            finally:
                frappe.set_user("Administrator")

            saved = frappe.get_doc("LMS Assignment Submission", name)

            self.assertEqual(saved.status, "Pass")
            self.assertEqual(
                saved.comments,
                "Evaluación realizada por el instructor.",
            )

    def test_evaluator_cannot_save_invalid_grade_when_not_marked(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.evaluator.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.grade = 20.01
            doc.grade_is_set = 0

            with self.assertRaises(frappe.ValidationError):
                doc.save()
        finally:
            frappe.set_user("Administrator")

    def test_unassigned_evaluator_cannot_grade_submission(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.bystander_evaluator.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.status = "Pass"
            with self.assertRaises(frappe.PermissionError):
                doc.save()
        finally:
            frappe.set_user("Administrator")

        self.assertEqual(
            frappe.db.get_value("LMS Assignment Submission", name, "status"),
            "Not Graded",
        )

    def test_instructor_of_another_course_cannot_grade_submission(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.other_instructor.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.status = "Pass"
            with self.assertRaises(frappe.PermissionError):
                doc.save()
        finally:
            frappe.set_user("Administrator")

        self.assertEqual(
            frappe.db.get_value("LMS Assignment Submission", name, "status"),
            "Not Graded",
        )

    def test_evaluator_cannot_create_submission_for_another_student(self):
        frappe.set_user(self.evaluator.email)
        try:
            doc = frappe.get_doc({
                "doctype": "LMS Assignment Submission",
                "assignment": self.assignment.name,
                "lesson": self.lesson.name,
                "member": self.student.email,
                "answer": "Submission created by evaluator",
            })
            with self.assertRaises(frappe.PermissionError):
                doc.insert()
        finally:
            frappe.set_user("Administrator")

    def test_evaluator_cannot_change_submission_owner(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.evaluator.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.member = self.other_student.email
            with self.assertRaises(frappe.PermissionError):
                doc.save()
        finally:
            frappe.set_user("Administrator")

        self.assertEqual(
            frappe.db.get_value("LMS Assignment Submission", name, "member"),
            self.student.email,
        )

    def test_evaluator_cannot_move_submission_to_another_assignment(self):
        name = self._make_submission(self.student.email)

        frappe.set_user(self.evaluator.email)
        try:
            doc = frappe.get_doc("LMS Assignment Submission", name)
            doc.assignment = self.other_assignment.name
            with self.assertRaises(frappe.PermissionError):
                doc.save()
        finally:
            frappe.set_user("Administrator")

        self.assertEqual(
            frappe.db.get_value("LMS Assignment Submission", name, "assignment"),
            self.assignment.name,
        )
