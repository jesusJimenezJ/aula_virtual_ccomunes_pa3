import frappe

from lms.lms.utils import get_course_gradebook
from lms.lms.test_helpers import BaseTestUtils


class TestCourseGradebook(BaseTestUtils):
        def setUp(self):
                super().setUp()
                frappe.set_user("Administrator")

                self.suffix = frappe.generate_hash(length=6)

                self.instructor = self._create_user(
                        f"cgb-instructor-{self.suffix}@example.com",
                        "Course",
                        "Instructor",
                        ["Course Creator"],
                )
                self.other_instructor = self._create_user(
                        f"cgb-other-{self.suffix}@example.com",
                        "Other",
                        "Instructor",
                        ["Course Creator"],
                )
                self.moderator = self._create_user(
                        f"cgb-moderator-{self.suffix}@example.com",
                        "Course",
                        "Moderator",
                        ["Moderator"],
                )
                self.student = self._create_user(
                        f"cgb-student-{self.suffix}@example.com",
                        "Course",
                        "Student",
                        ["LMS Student"],
                )
                self.outsider = self._create_user(
                        f"cgb-outsider-{self.suffix}@example.com",
                        "Outside",
                        "Student",
                        ["LMS Student"],
                )

                self.course = self._create_course(
                        title=f"Course Gradebook {self.suffix}",
                        instructor=self.instructor.name,
                )

                self._create_enrollment(
                        self.student.name,
                        self.course.name,
                )

                self.quiz = self._create_quiz(
                        self._create_quiz_questions(),
                        title=f"Gradebook Quiz {self.suffix}",
                )
                self.quiz_lesson = self._place_in_lesson(
                        self.course.name,
                        "LMS Quiz",
                        self.quiz.name,
                )

                self.assignment = self._create_assignment(
                        title=f"Gradebook Assignment {self.suffix}",
                )
                self.assignment_lesson = self._place_in_lesson(
                        self.course.name,
                        "LMS Assignment",
                        self.assignment.name,
                )

                self.exercise = self._create_programming_exercise(
                        title=f"Gradebook Exercise {self.suffix}",
                )
                self.exercise_lesson = self._place_in_lesson(
                        self.course.name,
                        "LMS Programming Exercise",
                        self.exercise.name,
                )

        def _create_quiz_submission(self, percentage, member=None):
                quiz = frappe.get_doc("LMS Quiz", self.quiz.name)

                # Distribución de puntos que permite representar exactamente el 60 %.
                marks_distribution = [5, 4, 6]
                if len(quiz.questions) != len(marks_distribution):
                        frappe.throw("Unexpected number of quiz questions in gradebook test.")

                for quiz_question, marks in zip(quiz.questions, marks_distribution):
                        quiz_question.marks = marks

                quiz.total_marks = sum(marks_distribution)
                quiz.save(ignore_permissions=True)

                target_score = round(quiz.total_marks * percentage / 100)

                # Seleccionar las preguntas correctas hasta alcanzar el puntaje objetivo.
                correct_indexes = set()
                accumulated_score = 0

                for index, marks in enumerate(marks_distribution):
                        if accumulated_score + marks <= target_score:
                                correct_indexes.add(index)
                                accumulated_score += marks

                if accumulated_score != target_score:
                        frappe.throw(
                                f"Cannot represent {percentage}% with the configured quiz marks."
                        )

                submission = frappe.get_doc({
                        "doctype": "LMS Quiz Submission",
                        "quiz": self.quiz.name,
                        "member": member or self.student.name,
                })

                for index, quiz_question in enumerate(quiz.questions):
                        question = frappe.get_doc(
                                "LMS Question",
                                quiz_question.question,
                        )

                        correct_option = next(
                                (
                                        question.get(f"option_{option_index}")
                                        for option_index in range(1, 9)
                                        if question.get(f"is_correct_{option_index}")
                                ),
                                None,
                        )

                        incorrect_option = next(
                                (
                                        question.get(f"option_{option_index}")
                                        for option_index in range(1, 9)
                                        if question.get(f"option_{option_index}")
                                        and not question.get(f"is_correct_{option_index}")
                                ),
                                None,
                        )

                        answer = (
                                correct_option
                                if index in correct_indexes
                                else incorrect_option
                        )

                        if answer is None:
                                frappe.throw(
                                        f"Test question {question.name} has no valid answer."
                                )

                        submission.append(
                                "result",
                                {
                                        "question_name": question.name,
                                        "answer": answer,
                                },
                        )

                submission.insert(ignore_permissions=True)
                return submission

        def _create_assignment_submission(
                self,
                grade=None,
                grade_is_set=0,
                member=None,
        ):
                submission = frappe.get_doc({
                        "doctype": "LMS Assignment Submission",
                        "assignment": self.assignment.name,
                        "lesson": self.assignment_lesson.name,
                        "member": member or self.student.name,
                        "answer": "Gradebook test submission",
                        "status": "Pass" if grade_is_set else "Not Graded",
                        "grade": grade,
                        "grade_is_set": grade_is_set,
                })
                submission.insert(ignore_permissions=True)
                return submission

        def _create_programming_submission(self, status="Passed"):
                submission = frappe.get_doc({
                        "doctype": "LMS Programming Exercise Submission",
                        "exercise": self.exercise.name,
                        "member": self.student.name,
                        "code": "print(1 + 1)",
                        "status": status,
                })
                submission.insert(ignore_permissions=True)
                return submission

        def _get_student_result(self):
                result = get_course_gradebook(self.course.name)
                return next(
                        row for row in result["students"]
                        if row["member"] == self.student.name
                )

        def test_gradebook_uses_direct_course_enrollment(self):
                result = get_course_gradebook(self.course.name)

                members = [row["member"] for row in result["students"]]

                self.assertIn(self.student.name, members)
                self.assertNotIn(self.outsider.name, members)
                self.assertEqual(result["course"], self.course.name)

        def test_gradebook_calculates_quiz_and_assignment_average_50_50(self):
                self._create_quiz_submission(60)
                self._create_assignment_submission(grade=16, grade_is_set=1)

                student = self._get_student_result()

                self.assertAlmostEqual(student["quiz_average"], 12.0)
                self.assertAlmostEqual(student["assignment_average"], 16.0)
                self.assertAlmostEqual(student["average"], 14.0)

        def test_ungraded_assignment_keeps_final_grade_pending(self):
                self._create_quiz_submission(100)
                self._create_assignment_submission(
                        grade=18,
                        grade_is_set=0,
                )

                student = self._get_student_result()

                self.assertEqual(student["quiz_average"], 20.0)
                self.assertIsNone(student["assignment_average"])
                self.assertIsNone(student["average"])

        def test_real_zero_is_counted_as_a_grade(self):
                self._create_quiz_submission(0)
                self._create_assignment_submission(
                        grade=0,
                        grade_is_set=1,
                )

                student = self._get_student_result()

                self.assertEqual(student["quiz_average"], 0.0)
                self.assertEqual(student["assignment_average"], 0.0)
                self.assertEqual(student["average"], 0.0)
                self.assertEqual(student["graded_count"], 2)

        def test_programming_exercise_does_not_affect_numeric_average(self):
                self._create_quiz_submission(60)
                self._create_assignment_submission(
                        grade=16,
                        grade_is_set=1,
                )
                self._create_programming_submission("Passed")

                student = self._get_student_result()

                self.assertAlmostEqual(student["average"], 14.0)
                self.assertEqual(len(student["programming_status"]), 1)
                self.assertEqual(
                        student["programming_status"][0]["status"],
                        "Passed",
                )

        def test_assigned_instructor_can_read_course_gradebook(self):
                frappe.set_user(self.instructor.name)
                try:
                        result = get_course_gradebook(self.course.name)
                        self.assertEqual(result["course"], self.course.name)
                finally:
                        frappe.set_user("Administrator")

        def test_moderator_can_read_course_gradebook(self):
                frappe.set_user(self.moderator.name)
                try:
                        result = get_course_gradebook(self.course.name)
                        self.assertEqual(result["course"], self.course.name)
                finally:
                        frappe.set_user("Administrator")

        def test_administrator_can_read_course_gradebook(self):
                frappe.set_user("Administrator")
                result = get_course_gradebook(self.course.name)
                self.assertEqual(result["course"], self.course.name)

        def test_other_instructor_cannot_read_course_gradebook(self):
                frappe.set_user(self.other_instructor.name)
                try:
                        with self.assertRaises(frappe.PermissionError):
                                get_course_gradebook(self.course.name)
                finally:
                        frappe.set_user("Administrator")

        def test_student_cannot_read_course_gradebook(self):
                frappe.set_user(self.student.name)
                try:
                        with self.assertRaises(frappe.PermissionError):
                                get_course_gradebook(self.course.name)
                finally:
                        frappe.set_user("Administrator")
