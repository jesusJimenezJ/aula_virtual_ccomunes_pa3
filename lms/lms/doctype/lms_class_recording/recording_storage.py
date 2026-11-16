import base64
import re
from urllib.parse import quote, urlparse

import frappe
import requests
from frappe import _
from frappe.storage import put_blob
from frappe.storage.blob import validate_upload


ZOOM_API_BASE = "https://api.zoom.us/v2"
ZOOM_TOKEN_URL = "https://zoom.us/oauth/token"

REQUEST_TIMEOUT = (10, 60)
DOWNLOAD_TIMEOUT = (15, 120)
CHUNK_SIZE = 1024 * 1024
MAX_RECORDING_SIZE = 2 * 1024 * 1024 * 1024
MAX_REDIRECTS = 5


def _zoom_error(message):
    frappe.throw(_(message))


def _get_zoom_settings(account_name):
    settings = frappe.get_doc("LMS Zoom Settings", account_name)

    if not settings.enabled:
        _zoom_error("The Zoom account is disabled.")

    if not settings.account_id or not settings.client_id:
        _zoom_error("The Zoom account configuration is incomplete.")

    secret = settings.get_password(
        fieldname="client_secret",
        raise_exception=False,
    )

    if not secret:
        _zoom_error("The Zoom client secret is not configured.")

    return settings, secret


def get_zoom_access_token(account_name):
    """Obtain a short-lived Zoom Server-to-Server OAuth token."""

    settings, secret = _get_zoom_settings(account_name)

    credentials = base64.b64encode(
        f"{settings.client_id}:{secret}".encode("utf-8")
    ).decode("ascii")

    try:
        response = requests.post(
            ZOOM_TOKEN_URL,
            params={
                "grant_type": "account_credentials",
                "account_id": settings.account_id,
            },
            headers={
                "Authorization": f"Basic {credentials}",
            },
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        )
    except requests.RequestException:
        _zoom_error("Could not connect to Zoom authentication.")

    if response.status_code != 200:
        _zoom_error("Zoom authentication failed.")

    try:
        token = response.json().get("access_token")
    except ValueError:
        token = None

    if not token:
        _zoom_error("Zoom did not return a valid access token.")

    return token


def _get_live_class(recording):
    live_class = frappe.get_doc(
        "LMS Live Class",
        recording.live_class,
    )

    if live_class.conferencing_provider != "Zoom":
        _zoom_error("Only Zoom recordings are supported.")

    if not live_class.zoom_account:
        _zoom_error("The Zoom account is not configured.")

    if not live_class.uuid and not live_class.meeting_id:
        _zoom_error("The Zoom meeting identifier is missing.")

    return live_class


def _get_zoom_recording_metadata(live_class, recording, token):
    meeting_id = live_class.uuid or live_class.meeting_id
    encoded_id = quote(str(meeting_id), safe="")

    try:
        response = requests.get(
            f"{ZOOM_API_BASE}/meetings/{encoded_id}/recordings",
            headers={"Authorization": f"Bearer {token}"},
            params={"page_size": 300},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        )
    except requests.RequestException:
        _zoom_error("Could not retrieve Zoom recording metadata.")

    if response.status_code != 200:
        _zoom_error("Zoom could not retrieve the recording metadata.")

    try:
        data = response.json()
    except ValueError:
        _zoom_error("Zoom returned invalid recording metadata.")

    # Do not silently ignore pagination: the recording might be on another page.
    files = list(data.get("recording_files") or [])
    next_page_token = data.get("next_page_token")
    seen_tokens = set()

    while next_page_token:
        if next_page_token in seen_tokens:
            _zoom_error("Zoom returned a repeated pagination token.")

        if len(seen_tokens) >= 19:
            _zoom_error("Zoom recording pagination exceeded its limit.")

        seen_tokens.add(next_page_token)

        try:
            response = requests.get(
                f"{ZOOM_API_BASE}/meetings/{encoded_id}/recordings",
                headers={"Authorization": f"Bearer {token}"},
                params={
                    "page_size": 300,
                    "next_page_token": next_page_token,
                },
                timeout=REQUEST_TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException:
            _zoom_error("Could not retrieve Zoom recording metadata.")

        if response.status_code != 200:
            _zoom_error("Zoom could not retrieve the recording metadata.")

        try:
            data = response.json()
        except ValueError:
            _zoom_error("Zoom returned invalid recording metadata.")

        files.extend(data.get("recording_files") or [])
        next_page_token = data.get("next_page_token")

    for item in files:
        if str(item.get("id")) == str(recording.zoom_file_id):
            return item

    _zoom_error("The recording file no longer exists in Zoom.")


def _validate_download_url(url):
    """Accept only HTTPS Zoom URLs. Never trust a URL from the client."""

    if not isinstance(url, str) or len(url) > 4096:
        _zoom_error("Zoom returned an invalid download URL.")

    parsed = urlparse(url)

    hostname = (parsed.hostname or "").lower()

    if (
        parsed.scheme != "https"
        or not hostname
        or not (
            hostname == "zoom.us"
            or hostname.endswith(".zoom.us")
        )
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        _zoom_error("Zoom returned an unsafe download URL.")

    return parsed


def _safe_filename(recording):
    title = recording.title or "Zoom recording"
    title = re.sub(r"[^a-zA-Z0-9._ -]", "_", title)
    title = title.strip(" ._")[:100] or "Zoom recording"

    return f"{title}.mp4"


class BoundedResponseStream:
    """File-like adapter for requests.Response.raw with a strict size limit."""

    def __init__(self, response, max_size):
        self.response = response
        self.raw = response.raw
        self.max_size = max_size
        self.bytes_read = 0

        self.raw.decode_content = True

    def read(self, size=-1):
        if size is None or size < 0:
            size = CHUNK_SIZE

        size = min(size, CHUNK_SIZE)

        remaining = self.max_size - self.bytes_read

        # Read one extra byte when at the limit to detect oversized content.
        data = self.raw.read(min(size, remaining + 1))

        self.bytes_read += len(data)

        if self.bytes_read > self.max_size:
            _zoom_error("The recording exceeds the maximum allowed size.")

        return data


def download_recording_stream(url, token, max_size):
    """Open a Zoom recording download without loading the file into memory."""

    parsed = _validate_download_url(url)
    original_origin = (parsed.scheme, parsed.hostname, parsed.port or 443)

    current_url = url

    for _ in range(MAX_REDIRECTS + 1):
        _validate_download_url(current_url)

        current = urlparse(current_url)
        current_origin = (
            current.scheme,
            current.hostname,
            current.port or 443,
        )

        # Do not forward OAuth credentials to another host.
        if current_origin != original_origin:
            _zoom_error("Zoom redirected the recording to an untrusted host.")

        try:
            response = requests.get(
                current_url,
                headers={"Authorization": f"Bearer {token}"},
                stream=True,
                timeout=DOWNLOAD_TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException:
            _zoom_error("Could not download the Zoom recording.")

        if response.status_code in (301, 302, 303, 307, 308):
            location = response.headers.get("Location")
            response.close()

            if not location:
                _zoom_error("Zoom returned an invalid redirect.")

            from urllib.parse import urljoin

            current_url = urljoin(current_url, location)
            continue

        if response.status_code != 200:
            response.close()
            _zoom_error("Zoom could not provide the recording file.")

        content_length = response.headers.get("Content-Length")

        if content_length:
            try:
                if int(content_length) > max_size:
                    response.close()
                    _zoom_error(
                        "The recording exceeds the maximum allowed size."
                    )
            except ValueError:
                response.close()
                _zoom_error("Zoom returned an invalid file size.")

        return response

    _zoom_error("Zoom exceeded the allowed number of redirects.")


def store_recording_file(recording, metadata, token):
    """Store a Zoom MP4 as a private Frappe File Blob."""

    if (metadata.get("file_type") or "").upper() != "MP4":
        _zoom_error("Only MP4 video recordings can be stored.")

    try:
        expected_size = int(metadata.get("file_size") or 0)
    except (TypeError, ValueError):
        _zoom_error("Zoom returned an invalid recording size.")

    if expected_size < 0 or expected_size > MAX_RECORDING_SIZE:
        _zoom_error("The recording exceeds the maximum allowed size.")

    download_url = metadata.get("download_url")
    _validate_download_url(download_url)

    response = download_recording_stream(
        download_url,
        token,
        MAX_RECORDING_SIZE,
    )

    try:
        stream = BoundedResponseStream(
            response,
            MAX_RECORDING_SIZE,
        )

        blob = put_blob(
            stream,
            is_private=True,
            filename=_safe_filename(recording),
        )

        if blob.mime_type != "video/mp4":
            _zoom_error("The downloaded file is not a valid MP4 video.")

        if blob.file_size <= 0 or blob.file_size > MAX_RECORDING_SIZE:
            _zoom_error("The downloaded recording has an invalid size.")

        if expected_size and blob.file_size != expected_size:
            _zoom_error("The downloaded recording size does not match Zoom.")

        filename = _safe_filename(recording)

        validate_upload(blob, filename)

        file_doc = frappe.new_doc("File")
        file_doc.file_name = filename
        file_doc.is_private = 1
        file_doc.attached_to_doctype = "LMS Class Recording"
        file_doc.attached_to_name = recording.name

        # The Blob was just stored by this trusted server-side operation.
        file_doc.blob = blob.name
        file_doc.flags.stored_blob = blob.name
        file_doc.flags.from_existing_blob = True
        file_doc.file_size = blob.file_size
        file_doc.set_blob_file_url(blob)

        # This is a server-created attachment after the batch authorization
        # performed by store_class_recording().
        file_doc.insert(ignore_permissions=True)

        return file_doc

    finally:
        response.close()


def store_class_recording(recording_name):
    """Download and attach a Zoom recording for an authorized batch author."""

    recording = frappe.get_doc(
        "LMS Class Recording",
        recording_name,
    )

    live_class = _get_live_class(recording)

    if not frappe.has_permission(
        "LMS Class Recording",
        "read",
        doc=recording,
    ):
        frappe.throw(
            _("You do not have permission to access this recording."),
            frappe.PermissionError,
        )

    from lms.lms.permissions import can_author_batch

    if not can_author_batch(live_class.batch_name):
        frappe.throw(
            _("You do not have permission to store recordings for this batch."),
            frappe.PermissionError,
        )

    if recording.recording_file:
        return {
            "file": recording.recording_file,
            "already_stored": True,
        }

    if recording.status != "Available":
        _zoom_error("The Zoom recording is not available yet.")

    token = get_zoom_access_token(live_class.zoom_account)

    metadata = _get_zoom_recording_metadata(
        live_class,
        recording,
        token,
    )

    if (metadata.get("status") or "").lower() != "completed":
        _zoom_error("Zoom has not finished processing this recording.")

    file_doc = store_recording_file(
        recording,
        metadata,
        token,
    )

    recording.recording_file = file_doc.name

    # Authorization was explicitly checked above.
    # Document validation still runs before saving.
    recording.save(ignore_permissions=True)

    return {
        "file": file_doc.name,
        "file_url": file_doc.file_url,
        "already_stored": False,
    }


@frappe.whitelist()
def store_recording(recording_name):
    """Whitelisted endpoint for authorized instructors and evaluators."""

    return store_class_recording(recording_name)
