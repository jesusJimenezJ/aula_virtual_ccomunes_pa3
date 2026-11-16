from unittest.mock import patch

import frappe

from lms.lms.test_helpers import BaseTestUtils
from lms.lms.doctype.lms_class_recording.recording_sync import (
    sync_class_recordings,
    get_zoom_recordings,
)


class TestRecordingSync(BaseTestUtils):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        token = frappe.generate_hash(length=8)

        cls.author = cls._create_user(
            f"sync-author-{token}@example.com",
            "Sync",
            "Author",
            ["Course Creator"],
        )

        cls.outsider = cls._create_user(
            f"sync-outsider-{token}@example.com",
            "Sync",
            "Outsider",
            ["Course Creator"],
        )

        cls.evaluator = cls._create_user(
            f"sync-evaluator-{token}@example.com",
            "Sync",
            "Evaluator",
            ["Batch Evaluator"],
        )

        cls._create_evaluator(cls.evaluator.name)

        cls.course = cls._create_course(
            title=f"Recording Sync Course {token}",
            instructor=cls.author.name,
        )

        cls.batch = cls._create_batch(
            course=cls.course.name,
            instructor=cls.author.name,
            evaluator=cls.evaluator.name,
            title=f"Recording Sync Batch {token}",
        )

        cls.live_class = frappe.get_doc({
            "doctype": "LMS Live Class",
            "batch_name": cls.batch.name,
            "title": f"Recording Sync Class {token}",
            "date": frappe.utils.nowdate(),
            "time": "10:00:00",
            "duration": 60,
            "timezone": "America/Lima",
            "host": "Administrator",
            "conferencing_provider": "Zoom",
            "zoom_account": "Test Zoom Account",
            "meeting_id": f"meeting-{token}",
            "uuid": f"meeting-uuid-{token}",
        })

        # Evita after_insert y cualquier integración externa.
        cls.live_class.set_new_name()
        cls.live_class.db_insert()

        cls.recording_id = f"zoom-file-{token}"

    def _zoom_response(self, recording_files=None, next_page_token=None):
        response = frappe._dict()
        response.status_code = 200
        response.json = lambda: {
            "recording_files": recording_files or [],
            "next_page_token": next_page_token,
        }
        return response

    def _recording_payload(self):
        return {
            "id": self.recording_id,
            "recording_type": "shared_screen_with_speaker_view",
            "file_type": "MP4",
            "file_size": 102400,
            "recording_start": "2026-11-13T10:00:00Z",
            "recording_end": "2026-11-13T10:02:00Z",
            "recording_duration": 120,
            "status": "completed",
        }

    def test_sync_creates_new_recording(self):
        response = self._zoom_response(
            [self._recording_payload()]
        )

        with (
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.authenticate",
                return_value="fake-token",
            ),
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.requests.get",
                return_value=response,
            ),
        ):
            frappe.set_user(self.author.name)
            result = sync_class_recordings(self.live_class.name)

        self.assertEqual(result["created"], 1)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["total"], 1)

        doc_name = frappe.db.get_value(
            "LMS Class Recording",
            {"recording_id": self.recording_id},
            "name",
        )
        self.assertTrue(doc_name)

        doc = frappe.get_doc("LMS Class Recording", doc_name)

        self.assertEqual(doc.live_class, self.live_class.name)
        self.assertEqual(doc.status, "Available")
        self.assertEqual(doc.duration, 2)
        self.assertEqual(doc.file_type, "MP4")

    def test_sync_updates_existing_recording_without_duplicate(self):
        existing = frappe.get_doc({
            "doctype": "LMS Class Recording",
            "live_class": self.live_class.name,
            "recording_id": self.recording_id,
            "zoom_file_id": self.recording_id,
            "title": "Old recording title",
            "status": "Processing",
        })
        existing.insert(ignore_permissions=True)

        response = self._zoom_response(
            [self._recording_payload()]
        )

        with (
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.authenticate",
                return_value="fake-token",
            ),
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.requests.get",
                return_value=response,
            ),
        ):
            frappe.set_user(self.author.name)
            result = sync_class_recordings(self.live_class.name)

        self.assertEqual(result["created"], 0)
        self.assertEqual(result["updated"], 1)

        updated = frappe.get_doc(
            "LMS Class Recording",
            existing.name,
        )

        self.assertEqual(updated.status, "Available")
        self.assertEqual(updated.duration, 2)

        count = frappe.db.count(
            "LMS Class Recording",
            {"recording_id": self.recording_id},
        )

        self.assertEqual(count, 1)

    def test_sync_rejects_unauthorized_instructor(self):
        with patch(
            "lms.lms.doctype.lms_class_recording.recording_sync.authenticate"
        ) as authenticate_mock:
            frappe.set_user(self.outsider.name)

            with self.assertRaises(frappe.PermissionError):
                sync_class_recordings(self.live_class.name)

            authenticate_mock.assert_not_called()

    def test_sync_handles_empty_zoom_recordings(self):
        response = self._zoom_response([])

        with (
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.authenticate",
                return_value="fake-token",
            ),
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.requests.get",
                return_value=response,
            ),
        ):
            frappe.set_user(self.author.name)
            result = sync_class_recordings(self.live_class.name)

        self.assertEqual(result["created"], 0)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["total"], 0)

    def test_get_zoom_recordings_uses_encoded_meeting_uuid(self):
        response = self._zoom_response([])

        with (
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.authenticate",
                return_value="fake-token",
            ),
            patch(
                "lms.lms.doctype.lms_class_recording.recording_sync.requests.get",
                return_value=response,
            ) as get_mock,
        ):
            recordings = get_zoom_recordings(self.live_class)

        self.assertEqual(recordings, [])

        requested_url = get_mock.call_args.args[0]

        self.assertIn(
            "meeting-uuid-",
            requested_url,
        )
        self.assertEqual(
            get_mock.call_args.kwargs["timeout"],
            30,
        )
