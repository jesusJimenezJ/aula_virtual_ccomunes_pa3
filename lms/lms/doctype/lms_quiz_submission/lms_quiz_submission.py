# Copyright (c) 2021, FOSS United and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import make_notification_logs
from frappe.model.document import Document
from frappe.utils import cint

from lms.lms.html_sanitizer import sanitize_rich_text


class LMSQuizSubmission(Document):
	def validate(self):
	    self.validate_submission_access()
	    self.validate_if_max_attempts_exceeded()
	    self.validate_result_integrity()
	    self.sanitize_result_html()
	    self.validate_marks()
	    self.set_percentage()


	def validate_submission_access(self):
	    from lms.lms.permissions import (
	        can_administer_assessment,
	        has_moderator_role,
	        is_site_administrator,
	    )

	    user = frappe.session.user
	    unrestricted = is_site_administrator(user) or has_moderator_role(user)

	    if self.is_new():
	        if self.member != user and not (
	            unrestricted
	            or can_administer_assessment("LMS Quiz", self.quiz, user=user)
	        ):
	            frappe.throw(
	                _("You cannot submit a quiz on behalf of another member."),
	                frappe.PermissionError,
	            )
	        return

	    previous = self.get_doc_before_save()
	    if not previous:
	        frappe.throw(
	            _("The original quiz submission could not be verified."),
	            frappe.PermissionError,
	        )

	    if self.member != previous.member or self.quiz != previous.quiz:
	        frappe.throw(
	            _("The member and quiz of a submission cannot be changed."),
	            frappe.PermissionError,
	        )

	    if unrestricted:
	        return

	    if not can_administer_assessment("LMS Quiz", previous.quiz, user=user):
	        frappe.throw(
	            _("You are not allowed to modify a submitted quiz."),
	            frappe.PermissionError,
	        )

	    old_rows = {
	        row.question_name: row
	        for row in (previous.get("result") or [])
	    }
	    new_rows = {
	        row.question_name: row
	        for row in (self.get("result") or [])
	    }

	    if set(old_rows) != set(new_rows):
	        frappe.throw(
	            _("The questions in a submitted quiz cannot be changed."),
	            frappe.PermissionError,
	        )

	    immutable_fields = (
	        "question",
	        "answer",
	        "is_correct",
	        "question_type",
	        "marks_out_of",
	    )

	    for question_name, old_row in old_rows.items():
	        new_row = new_rows[question_name]

	        for field in immutable_fields:
	            if old_row.get(field) != new_row.get(field):
	                frappe.throw(
	                    _("Only open-ended question grades can be modified."),
	                    frappe.PermissionError,
	                )

	        if (
	            old_row.question_type != "Open Ended"
	            and old_row.marks != new_row.marks
	        ):
	            frappe.throw(
	                _("Objective question grades cannot be modified manually."),
	                frappe.PermissionError,
	            )

	def sanitize_result_html(self):
		"""A child doctype fires no doc_events, so the parent cleans its rows. Both fields
		render outside the SPA (reports, exports, the jinja portal)."""
		for row in self.result:
			row.answer = sanitize_rich_text(row.answer)
			row.question = sanitize_rich_text(row.question)

	def on_update(self):
		self.notify_member()

	def validate_if_max_attempts_exceeded(self):
	    if not self.is_new():
	        return

	    max_attempts = frappe.db.get_value(
	        "LMS Quiz", self.quiz, "max_attempts"
	    )

	    if not max_attempts or cint(max_attempts) <= 0:
	        return

	    current_user_submission_count = frappe.db.count(
	        self.doctype,
	        filters={"quiz": self.quiz, "member": self.member},
	    )

	    if current_user_submission_count >= cint(max_attempts):
	        frappe.throw(
	            _("You have reached the maximum number of attempts for this quiz."),
	            MaximumAttemptsExceededError,
	        )


	def validate_result_integrity(self):
	    from functools import lru_cache
	    from lms.lms.doctype.lms_quiz.lms_quiz import (
	        check_input_answers,
	        get_question_details,
	        verify_answer,
	    )
	    from lms.lms.doctype.lms_question.lms_question import QUESTION_OPTION_FIELDS

	    if not self.quiz:
	        frappe.throw(_("A quiz is required."), frappe.ValidationError)

	    quiz = frappe.db.get_value(
	        "LMS Quiz",
	        self.quiz,
	        ["total_marks", "passing_percentage", "enable_negative_marking", "marks_to_cut"],
	        as_dict=True,
	    )

	    if not quiz:
	        frappe.throw(_("Invalid quiz."), frappe.ValidationError)

	    questions = frappe.get_all(
	        "LMS Quiz Question",
	        filters={"parent": self.quiz},
	        fields=["question", "marks", "type", "question_detail"],
	    )
	    questions_by_name = {q.question: q for q in questions}
	    seen_questions = set()

	    def choices_answer_is_correct(question_name, answer):
	        if not isinstance(answer, str) or not answer:
	            return False

	        details = get_question_details(question_name)
	        options = [
	            details.get(field)
	            for field in QUESTION_OPTION_FIELDS
	            if isinstance(details.get(field), str) and details.get(field)
	        ]

	        @lru_cache(maxsize=None)
	        def parse(position, used_mask):
	            if position == len(answer):
	                if not used_mask:
	                    return frozenset()

	                selected = [
	                    option
	                    for index, option in enumerate(options)
	                    if used_mask & (1 << index)
	                ]
	                return frozenset({bool(verify_answer(question_name, selected))})

	            outcomes = set()

	            for index, option in enumerate(options):
	                bit = 1 << index
	                if used_mask & bit:
	                    continue
	                if not answer.startswith(option, position):
	                    continue

	                next_position = position + len(option)

	                if next_position == len(answer):
	                    outcomes.update(parse(next_position, used_mask | bit))
	                elif answer.startswith(", ", next_position):
	                    outcomes.update(parse(next_position + 2, used_mask | bit))

	            return frozenset(outcomes)

	        outcomes = parse(0, 0)
	        return outcomes == frozenset({True})

	    for row in self.result:
	        question_name = row.get("question_name")

	        if not question_name or question_name not in questions_by_name:
	            frappe.throw(
	                _("A submitted question does not belong to this quiz."),
	                frappe.ValidationError,
	            )

	        if question_name in seen_questions:
	            frappe.throw(
	                _("A question cannot appear more than once in a submission."),
	                frappe.ValidationError,
	            )

	        seen_questions.add(question_name)

	        question = questions_by_name[question_name]
	        question_type = question.type

	        row.question_type = question_type
	        row.marks_out_of = cint(question.marks)

	        if question_type == "Open Ended":
	            row.is_correct = 0
	            if self.is_new():
	                row.marks = 0
	            continue

	        answer = row.get("answer") or ""

	        if question_type == "User Input":
	            correct = bool(check_input_answers(question_name, answer))
	        else:
	            correct = choices_answer_is_correct(question_name, answer)

	        row.is_correct = 1 if correct else 0

	        if correct:
	            row.marks = cint(question.marks)
	        elif quiz.enable_negative_marking:
	            row.marks = -cint(quiz.marks_to_cut)
	        else:
	            row.marks = 0

	    self.score_out_of = cint(quiz.total_marks)
	    self.passing_percentage = cint(quiz.passing_percentage)
	    self._quiz_negative_marking = bool(quiz.enable_negative_marking)
	    self._quiz_marks_to_cut = cint(quiz.marks_to_cut)

	def validate_marks(self):
	    self.score = 0

	    for row in self.result:
	        marks = cint(row.marks)
	        maximum = cint(row.marks_out_of)

	        if marks > maximum:
	            frappe.throw(
	                _(
	                    "Marks for question number {0} cannot be greater than the marks allotted for that question."
	                ).format(row.idx),
	                frappe.ValidationError,
	            )

	        if row.question_type == "Open Ended":
	            if marks < 0:
	                frappe.throw(
	                    _("Open-ended questions cannot have negative marks."),
	                    frappe.ValidationError,
	                )
	        elif marks < 0:
	            allowed_negative_mark = (
	                self._quiz_negative_marking
	                and marks == -self._quiz_marks_to_cut
	            )
	            if not allowed_negative_mark:
	                frappe.throw(
	                    _("Invalid negative marking for question number {0}.").format(row.idx),
	                    frappe.ValidationError,
	                )
	        elif marks not in (0, maximum):
	            frappe.throw(
	                _("Invalid automatic score for question number {0}.").format(row.idx),
	                frappe.ValidationError,
	            )

	        self.score += marks

	def set_percentage(self):
	    if cint(self.score_out_of) > 0:
	        self.percentage = max(
	            0,
	            (cint(self.score) / cint(self.score_out_of)) * 100,
	        )
	    else:
	        self.percentage = 0

	def notify_member(self):
		if self.score != 0 and self.has_value_changed("score"):
			notification = frappe._dict(
				{
					"subject": _("You have got a score of {0} for the quiz {1}").format(
						(frappe.bold(self.score)), frappe.bold(self.quiz_title)
					),
					"email_content": _(
						"There has been an update on your submission. You have got a score of {0} for the quiz {1}"
					).format(frappe.bold(self.score), frappe.bold(self.quiz_title)),
					"document_type": self.doctype,
					"document_name": self.name,
					"for_user": self.member,
					"from_user": frappe.session.user,
					"type": "Alert",
					"link": "",
				}
			)

			make_notification_logs(notification, [self.member])


class MaximumAttemptsExceededError(frappe.DuplicateEntryError):
	pass
