import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder import Bracket
from pypika.terms import LiteralValue

from lms.lms.permissions import (
    authored_batch_condition,
    can_author_batch,
    is_site_administrator,
)
from lms.lms.utils import has_moderator_role


class LMSClassRecording(Document):
    def validate(self):
        self.validate_live_class()
        self.validate_recording_data()

    def validate_live_class(self):
        if not self.live_class:
            frappe.throw(_("A live class is required."))

        live_class = frappe.db.get_value(
            "LMS Live Class",
            self.live_class,
            ["name", "batch_name", "conferencing_provider"],
            as_dict=True,
        )

        if not live_class:
            frappe.throw(_("The selected live class does not exist."))

        if live_class.conferencing_provider != "Zoom":
            frappe.throw(
                _("Recordings are currently supported only for Zoom classes.")
            )

        if not can_author_batch(live_class.batch_name):
            frappe.throw(
                _("You do not have permission to manage recordings for this batch."),
                frappe.PermissionError,
            )

    def validate_recording_data(self):
        if self.duration is not None and self.duration < 0:
            frappe.throw(_("Recording duration cannot be negative."))

        if self.file_size is not None and self.file_size < 0:
            frappe.throw(_("Recording file size cannot be negative."))

        if self.status not in ("Processing", "Available", "Unavailable"):
            frappe.throw(_("Invalid recording status."))

    def before_save(self):
        if self.is_new():
            return

        old = frappe.db.get_value(
            self.doctype,
            self.name,
            ["live_class", "recording_id"],
            as_dict=True,
        )

        if old and old.live_class != self.live_class:
            frappe.throw(
                _("A recording cannot be moved to another live class.")
            )

        if old and old.recording_id != self.recording_id:
            frappe.throw(_("The Zoom recording ID cannot be changed."))


def has_permission(doc, ptype="read", user=None):
    """Restrict recordings to authorized batch authors and enrolled students."""
    user = user or frappe.session.user

    if is_site_administrator(user) or has_moderator_role(user):
        return True

    read_ptypes = ("read", "select", "print")

    # Always use the stored parent for an existing recording.
    stored_live_class = None
    if not doc.is_new():
        stored_live_class = frappe.db.get_value(
            "LMS Class Recording",
            doc.name,
            "live_class",
        )

    live_class_name = stored_live_class or doc.get("live_class")
    if not live_class_name:
        return False

    live_class = frappe.db.get_value(
        "LMS Live Class",
        live_class_name,
        ["name", "batch_name"],
        as_dict=True,
    )

    if not live_class or not live_class.batch_name:
        return False

    batch = live_class.batch_name

    if ptype not in read_ptypes:
        proposed_live_class = doc.get("live_class")
        proposed_batch = (
            frappe.db.get_value(
                "LMS Live Class",
                proposed_live_class,
                "batch_name",
            )
            if proposed_live_class
            else None
        )

        return (
            can_author_batch(batch, user=user)
            and (
                not proposed_batch
                or can_author_batch(proposed_batch, user=user)
            )
        )

    if can_author_batch(batch, user=user):
        return True

    return bool(
        frappe.db.exists(
            "LMS Batch Enrollment",
            {"batch": batch, "member": user},
        )
    )


def get_permission_query_conditions(user=None):
    """Filter recording lists to the user's enrolled or authorized batches."""
    user = user or frappe.session.user

    if is_site_administrator(user) or has_moderator_role(user):
        return ""

    recording = frappe.qb.DocType("LMS Class Recording")
    live_class = frappe.qb.DocType("LMS Live Class")
    enrollment = frappe.qb.DocType("LMS Batch Enrollment")

    member = LiteralValue(frappe.db.escape(user))

    enrolled_batches = (
        frappe.qb.from_(enrollment)
        .select(enrollment.batch)
        .where(enrollment.member == member)
    )

    visible_batches = Bracket(
        live_class.batch_name.isin(enrolled_batches)
        | authored_batch_condition(live_class.batch_name, user)
    )

    visible_live_classes = (
        frappe.qb.from_(live_class)
        .select(live_class.name)
        .where(visible_batches)
    )

    condition = recording.live_class.isin(visible_live_classes)

    return condition.get_sql(
        with_namespace=True,
        quote_char="`" if frappe.db.db_type == "mariadb" else '"',
    )
