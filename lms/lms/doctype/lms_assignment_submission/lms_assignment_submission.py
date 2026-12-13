# Copyright (c) 2021, Frappe and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import make_notification_logs
from frappe.model.document import Document
from frappe.utils import validate_url

from lms.lms.html_sanitizer import sanitize_rich_text
from lms.lms.schedule_utils import assert_within_schedule
from lms.lms.permissions import can_administer_assessment, has_moderator_role, is_site_administrator
from lms.lms.utils import get_attachable_files, get_lms_route, validate_attachable_file


class LMSAssignmentSubmission(Document):
	def validate(self):
		self.enforce_member_ownership()
		self.prevent_editing_graded_submission()
		self.enforce_grading_permission()
		self.validate_grading_justification()
		self.validate_grade()
		self.sanitize_rich_text_fields()
		self.validate_schedule_window()
		self.validate_duplicates()
		self.validate_url()
		validate_attachable_file(self, "assignment_attachment")
		self.validate_status()

	def sanitize_rich_text_fields(self):
		"""Drop form controls the framework's allowlist keeps: `comments` is mailed as
		`email_content`, and both fields render outside the SPA where v-safe-html does not."""
		for field in ("comments", "answer"):
			self.set(field, sanitize_rich_text(self.get(field)))

	def is_site_moderator(self):
		"""Site administrators and moderators retain administrative access."""
		user = frappe.session.user
		return is_site_administrator(user) or has_moderator_role(user)

	def is_assessment_administrator(self):
		"""Check authority over this specific assignment, not merely a role."""
		if self.is_site_moderator():
			return True
		if not self.assignment:
			return False
		return can_administer_assessment(
			"LMS Assignment",
			self.assignment,
			user=frappe.session.user,
		)

	def validate_schedule_window(self):
		"""Only assessment administrators may work outside the submission window."""
		if self.is_assessment_administrator():
			return

		if not self.assignment:
			return

		schedule = frappe.db.get_value(
			"LMS Assignment",
			self.assignment,
			["title", "enable_scheduling", "schedule_start", "schedule_end"],
			as_dict=True,
		)
		if not schedule:
			return

		assert_within_schedule(
			schedule.enable_scheduling,
			schedule.schedule_start,
			schedule.schedule_end,
			label=schedule.title or _("This assignment"),
		)

	def enforce_grading_permission(self):
		"""Only administrators of this assessment may change grading fields."""
		if self.is_site_moderator():
			return

		can_grade = (
			self.member != frappe.session.user
			and self.is_assessment_administrator()
		)
		if can_grade:
			return

		previous = None if self.is_new() else self.get_doc_before_save()
		defaults = {
			"status": "Not Graded",
			"comments": None,
			"evaluator": None,
			"grade": None,
			"grade_is_set": 0,
		}
		for field, default in defaults.items():
			setattr(self, field, previous.get(field) if previous else default)
	def validate_grading_justification(self):
		"""Require a documented justification whenever a grade is changed."""

		if self.is_new():
			return

		previous = self.get_doc_before_save()

		if not previous:
			return

		grade_changed = (
			self.grade != previous.grade
			or bool(self.grade_is_set) != bool(previous.grade_is_set)
		)

		if not grade_changed:
			return

		if not self.is_site_moderator() and not self.is_assessment_administrator():
			return

		from frappe.utils import strip_html_tags

		justification = strip_html_tags(self.comments or "").strip()
		previous_justification = strip_html_tags(previous.comments or "").strip()

		if len(justification) < 20:
			frappe.throw(
				_("Debes proporcionar una sustentación de al menos 20 caracteres antes de registrar o modificar la calificación.")
			)

		if justification == previous_justification:
			frappe.throw(
				_("Debes proporcionar una nueva sustentación para justificar el cambio de calificación.")
			)

	def prevent_editing_graded_submission(self):
		if self.is_new() or self.is_site_moderator():
			return

		previous = self.get_doc_before_save()
		if not previous or previous.member != frappe.session.user:
			return

		content_changed = (
			previous.answer != self.answer
			or previous.assignment_attachment != self.assignment_attachment
		)
		if content_changed and previous.status != "Not Graded":
			frappe.throw(
				_("You cannot modify a submission that has already been graded."),
				frappe.PermissionError,
			)

	def validate_grade(self):
		"""Validate the 0-20 grade and derive its status automatically."""
		import math

		grade_is_set = bool(self.grade_is_set)

		if self.grade in (None, ""):
			if grade_is_set:
				frappe.throw(
					_("A numeric grade is required when the grade is marked as recorded.")
				)
			self.status = "Not Graded"
			return

		try:
			grade = float(self.grade)
		except (TypeError, ValueError):
			frappe.throw(_("The grade must be a valid number."))

		if not math.isfinite(grade) or not 0 <= grade <= 20:
			frappe.throw(_("The grade must be between 0 and 20."))

		if not grade_is_set:
			self.status = "Not Graded"
			return

		self.status = "Pass" if grade >= 11 else "Fail"

	def enforce_member_ownership(self):
		"""New submissions belong to their creator; existing ownership is immutable."""
		if self.is_site_moderator():
			return

		user = frappe.session.user
		previous = None if self.is_new() else self.get_doc_before_save()

		if previous:
			if previous.member != self.member:
				frappe.throw(
					_("You cannot change the owner of an existing submission."),
					frappe.PermissionError,
				)
			if previous.assignment != self.assignment:
				frappe.throw(
					_("You cannot move a submission to another assignment."),
					frappe.PermissionError,
				)
			return

		if self.member and self.member != user:
			frappe.throw(
				_("You can only submit assignments for your own account."),
				frappe.PermissionError,
			)
		self.member = user

	def on_update(self):
		self.validate_private_attachments()

	def validate_duplicates(self):
		if frappe.db.exists(
			"LMS Assignment Submission",
			{"assignment": self.assignment, "member": self.member, "name": ["!=", self.name]},
		):
			title = (
				frappe.db.get_value("Course Lesson", self.lesson, "title")
				if self.lesson
				else frappe.db.get_value("LMS Assignment", self.assignment, "title")
			)
			frappe.throw(_("A submission for {0} by {1} already exists.").format(title, self.member_name))

	def validate_url(self):
		if self.type == "URL" and not validate_url(self.answer, True, ["http", "https"]):
			frappe.throw(_("Please enter a valid URL."))

	def validate_status(self):
		if self.is_new():
			return
		doc_before_save = self.get_doc_before_save()
		if not doc_before_save:
			return
		if doc_before_save.status != self.status or doc_before_save.comments != self.comments:
			self.trigger_update_notification()

	def validate_private_attachments(self):
		if self.type == "Text":
			from bs4 import BeautifulSoup

			soup = BeautifulSoup(self.answer, "html.parser")
			images = soup.find_all("img")
			self.attach_images_to_document(images)

	def attach_images_to_document(self, images):
		sources = []
		for img in images:
			src = img.get("src", "")
			if src.startswith("/private/files/"):
				sources.append(src)

		files = get_attachable_files(sources, self, frappe.session.user)
		for src in sources:
			file = files.get(src)
			if file:
				frappe.db.set_value(
					"File",
					file.name,
					{
						"attached_to_doctype": self.doctype,
						"attached_to_name": self.name,
						"attached_to_field": "answer",
					},
				)

	def trigger_update_notification(self):
		notification = frappe._dict(
			{
				"subject": _("The instructor has left a comment on your assignment {0}").format(
					frappe.bold(self.assignment_title)
				),
				"email_content": self.comments,
				"document_type": self.doctype,
				"document_name": self.name,
				"from_user": self.evaluator,
				"type": "Alert",
				"link": get_lms_route(f"assignment-submission/{self.assignment}/{self.name}"),
			}
		)
		make_notification_logs(notification, [self.member])
