# Copyright (c) 2026, Frappe and Contributors
# For license information, please see license.txt

import json

import frappe

from lms.lms.doctype.lms_quiz.lms_quiz import submit_quiz
from lms.lms.test_helpers import BaseTestUtils


class TestQuizManualGrading(BaseTestUtils):
    """Integration tests for manual grading of open-ended quiz answers."""

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

        self.suffix = frappe.generate_hash(length=6)

        self.instructor = self._create_user(
            f"qmg-instructor-{self.suffix}@example.com",
            "Ivy",
            "Instructor",
            ["Course Creator"],
        )
        self.member = self._create_user(
            f"qmg-member-{self.suffix}@example.com",
            "Mel",
            "Member",
            ["LMS Student"],
        )
        self.outsider = self._create_user(
            f"qmg-outsider-{self.suffix}@example.com",
            "Ove",
            "Outsider",
            ["Course Creator"],
        )

        self.course = self._create_course(
            title=f"Manual Grading Course {self.suffix}",
            instructor=self.instructor.name,
        )

        self.open_question = frappe.new_doc("LMS Question")
        self.open_question.update({
            "question": f"Explain the concept {self.suffix}.",
            "type": "Open Ended",
            "marks": 5,
        })
        self.open_question.insert()

        self.quiz = frappe.new_doc("LMS Quiz")
        self.quiz.update({
            "title": f"Manual Grading Quiz {self.suffix}",
            "passing_percentage": 70,
            "total_marks": 5,
        })
        self.quiz.append("questions", {
            "question": self.open_question.name,
            "marks": 5,
        })
        self.quiz.insert()

        self._place_in_lesson(self.course.name, "LMS Quiz", self.quiz.name)
        self._create_enrollment(self.member.name, self.course.name)

        results = [{
            "question_name": self.open_question.name,
            "answer": ["This is my explanation."],
        }]

        frappe.set_user(self.member.name)
        try:
            response = submit_quiz(self.quiz.name, json.dumps(results))
        finally:
            frappe.set_user("Administrator")

        self.submission_name = response["submission"]

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def test_instructor_can_grade_open_ended_answer_and_score_is_persisted(self):
        frappe.set_user(self.instructor.name)
        try:
            submission = frappe.get_doc(
                "LMS Quiz Submission", self.submission_name
            )
            open_result = submission.result[0]
            open_result.marks = 3
            submission.save()
        finally:
            frappe.set_user("Administrator")

        saved = frappe.get_doc("LMS Quiz Submission", self.submission_name)

        self.assertEqual(saved.result[0].marks, 3)
        self.assertEqual(saved.score, 3)
        self.assertEqual(saved.percentage, 60)

    def test_unassigned_course_creator_cannot_grade_submission(self):
        frappe.set_user(self.outsider.name)
        try:
            submission = frappe.get_doc(
                "LMS Quiz Submission", self.submission_name
            )
            submission.result[0].marks = 3

            with self.assertRaises(frappe.PermissionError):
                submission.save()
        finally:
            frappe.set_user("Administrator")
