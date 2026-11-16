import math
from datetime import timezone

import frappe
import requests
from frappe import _
from frappe.utils import get_datetime

from lms.lms.doctype.lms_batch.lms_batch import authenticate
from lms.lms.permissions import can_author_batch


ZOOM_API_BASE = "https://api.zoom.us/v2"
REQUEST_TIMEOUT = 30
PAGE_SIZE = 300
MAX_PAGES = 20


def get_zoom_recordings(live_class):
    """Retrieve all recording files from a Zoom meeting."""

    if live_class.conferencing_provider != "Zoom":
        frappe.throw(_("Only Zoom classes support recording synchronization."))

    if not live_class.zoom_account:
        frappe.throw(_("The Zoom account is not configured for this class."))

    meeting_identifier = live_class.uuid or live_class.meeting_id

    if not meeting_identifier:
        frappe.throw(_("The Zoom meeting identifier is missing."))

    token = authenticate(live_class.zoom_account)

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    encoded_identifier = requests.utils.quote(
        meeting_identifier,
        safe="",
    )

    recordings = []
    next_page_token = None
    seen_page_tokens = set()

    for _ in range(MAX_PAGES):
        params = {"page_size": PAGE_SIZE}

        if next_page_token:
            if next_page_token in seen_page_tokens:
                frappe.throw(_("Zoom returned a repeated pagination token."))

            seen_page_tokens.add(next_page_token)
            params["next_page_token"] = next_page_token

        try:
            response = requests.get(
                f"{ZOOM_API_BASE}/meetings/{encoded_identifier}/recordings",
                headers=headers,
                params=params,
                timeout=REQUEST_TIMEOUT,
            )
        except requests.RequestException:
            frappe.throw(_("Could not connect to Zoom to retrieve recordings."))

        if response.status_code != 200:
            frappe.throw(
                _("Zoom could not return the meeting recordings. HTTP status: {0}").format(
                    response.status_code
                )
            )

        try:
            data = response.json()
        except ValueError:
            frappe.throw(_("Zoom returned an invalid response."))

        recordings.extend(data.get("recording_files") or [])

        next_page_token = data.get("next_page_token")

        if not next_page_token:
            return recordings

    frappe.throw(_("Zoom recording pagination exceeded the allowed limit."))


def _recording_status(zoom_status):
    status = (zoom_status or "").lower()

    if status == "completed":
        return "Available"

    if status in ("processing", "completed_with_errors"):
        return "Processing"

    if status in ("failed", "deleted"):
        return "Unavailable"

    return "Processing"


def _recording_duration(recording):
    duration = recording.get("recording_duration")

    if duration is not None:
        try:
            return max(0, math.ceil(float(duration) / 60))
        except (TypeError, ValueError):
            pass

    start = recording.get("recording_start")
    end = recording.get("recording_end")

    if start and end:
        try:
            seconds = (
                get_datetime(end) - get_datetime(start)
            ).total_seconds()
            return max(0, math.ceil(seconds / 60))
        except (TypeError, ValueError):
            pass

    return 0


def _recording_start_datetime(recording, live_class):
    """Convert Zoom timestamps to a MariaDB-compatible UTC datetime."""

    value = recording.get("recording_start") or live_class.date
    recording_start = get_datetime(value)

    if recording_start.tzinfo is not None:
        recording_start = recording_start.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    return recording_start


def _recording_title(live_class, recording):
    suffix = (
        recording.get("recording_type")
        or recording.get("file_type")
        or _("Recording")
    )

    return f"{live_class.title} - {suffix}"


def sync_class_recordings(live_class_name):
    """Synchronize Zoom recording metadata for an authorized live class."""

    live_class = frappe.get_doc("LMS Live Class", live_class_name)

    if not can_author_batch(live_class.batch_name):
        frappe.throw(
            _("You do not have permission to synchronize recordings for this batch."),
            frappe.PermissionError,
        )

    recordings = get_zoom_recordings(live_class)

    created = 0
    updated = 0

    for recording in recordings:
        zoom_file_id = recording.get("id")

        if not zoom_file_id:
            continue

        recording_id = str(zoom_file_id)

        try:
            file_size = max(0, int(recording.get("file_size") or 0))
        except (TypeError, ValueError):
            file_size = 0

        values = {
            "live_class": live_class.name,
            "recording_id": recording_id,
            "zoom_file_id": recording_id,
            "title": _recording_title(live_class, recording),
            "recording_start": _recording_start_datetime(
                recording, live_class
            ),
            "duration": _recording_duration(recording),
            "file_type": recording.get("file_type"),
            "file_size": file_size,
            "status": _recording_status(recording.get("status")),
        }

        existing_name = frappe.db.get_value(
            "LMS Class Recording",
            {"recording_id": recording_id},
            "name",
        )

        if existing_name:
            doc = frappe.get_doc(
                "LMS Class Recording",
                existing_name,
            )

            if doc.live_class != live_class.name:
                frappe.throw(
                    _("Recording ID {0} already belongs to another class.").format(
                        recording_id
                    )
                )

            doc.update(values)
            doc.save(ignore_permissions=True)
            updated += 1

        else:
            doc = frappe.get_doc(
                {
                    "doctype": "LMS Class Recording",
                    **values,
                }
            )
            doc.insert(ignore_permissions=True)
            created += 1

    # Frappe manages the transaction at request/test level.
    # Do not commit or rollback inside this function.

    return {
        "created": created,
        "updated": updated,
        "total": len(recordings),
    }


@frappe.whitelist()
def synchronize_recordings(live_class_name: str):
    """Whitelisted endpoint for authorized batch instructors."""

    return sync_class_recordings(live_class_name)
