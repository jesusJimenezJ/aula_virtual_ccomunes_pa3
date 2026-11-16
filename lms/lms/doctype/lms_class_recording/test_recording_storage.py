
import io
import unittest
from unittest.mock import patch

import frappe
import requests

from lms.lms.test_helpers import BaseTestUtils
from lms.lms.doctype.lms_class_recording import recording_storage as storage


# ============================================================
# RESPUESTAS SIMULADAS
# ============================================================

class FakeRaw:
    def __init__(self, content):
        self.stream = io.BytesIO(content)
        self.decode_content = False

    def read(self, size=-1):
        return self.stream.read(size)


class FakeResponse:
    def __init__(self, status_code, headers=None, content=b""):
        self.status_code = status_code
        self.headers = headers or {}
        self.raw = FakeRaw(content)
        self.closed = False

    def close(self):
        self.closed = True


# ============================================================
# VALIDACIONES DE URL Y STREAMING
# ============================================================

class TestRecordingStorage(unittest.TestCase):

    def test_validate_accepts_zoom_https_url(self):
        parsed = storage._validate_download_url(
            "https://us02web.zoom.us/rec/download/example"
        )

        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.hostname, "us02web.zoom.us")

    def test_validate_rejects_external_domain(self):
        with self.assertRaises(frappe.ValidationError):
            storage._validate_download_url(
                "https://zoom.us.attacker.example/file.mp4"
            )

    def test_validate_rejects_http(self):
        with self.assertRaises(frappe.ValidationError):
            storage._validate_download_url(
                "http://zoom.us/recording.mp4"
            )

    def test_validate_rejects_nonstandard_port(self):
        with self.assertRaises(frappe.ValidationError):
            storage._validate_download_url(
                "https://zoom.us:8443/recording.mp4"
            )

    def test_validate_rejects_url_with_credentials(self):
        with self.assertRaises(frappe.ValidationError):
            storage._validate_download_url(
                "https://user:password@zoom.us/recording.mp4"
            )

    def test_safe_filename_removes_unsafe_characters(self):
        recording = frappe._dict(
            title="../../Grabación <script>.mp4"
        )

        filename = storage._safe_filename(recording)

        self.assertTrue(filename.endswith(".mp4"))
        self.assertNotIn("/", filename)
        self.assertNotIn("<", filename)
        self.assertNotIn(">", filename)

    def test_bounded_stream_accepts_content_within_limit(self):
        response = FakeResponse(200, content=b"1234")
        stream = storage.BoundedResponseStream(response, 4)

        self.assertEqual(stream.read(4), b"1234")
        self.assertEqual(stream.bytes_read, 4)

    def test_bounded_stream_rejects_oversized_content(self):
        response = FakeResponse(200, content=b"12345")
        stream = storage.BoundedResponseStream(response, 4)

        self.assertEqual(stream.read(4), b"1234")

        with self.assertRaises(frappe.ValidationError):
            stream.read(1)

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.get"
    )
    def test_download_rejects_external_redirect(self, mock_get):
        response = FakeResponse(
            302,
            headers={
                "Location": "https://attacker.example/file.mp4"
            },
        )
        mock_get.return_value = response

        with self.assertRaises(frappe.ValidationError):
            storage.download_recording_stream(
                "https://zoom.us/recording.mp4",
                "fake-token",
                1024,
            )

        self.assertTrue(response.closed)
        mock_get.assert_called_once()

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.get"
    )
    def test_download_accepts_same_origin_redirect(self, mock_get):
        redirect = FakeResponse(
            302,
            headers={
                "Location": "/recording-final.mp4"
            },
        )

        final_response = FakeResponse(
            200,
            headers={"Content-Length": "4"},
            content=b"data",
        )

        mock_get.side_effect = [redirect, final_response]

        result = storage.download_recording_stream(
            "https://zoom.us/recording.mp4",
            "fake-token",
            1024,
        )

        self.assertIs(result, final_response)
        self.assertTrue(redirect.closed)
        self.assertEqual(mock_get.call_count, 2)

        for call in mock_get.call_args_list:
            self.assertEqual(
                call.kwargs["headers"]["Authorization"],
                "Bearer fake-token",
            )


# ============================================================
# AUTENTICACIÓN OAUTH Y METADATOS DE ZOOM
# ============================================================

class TestZoomOAuthAndMetadata(unittest.TestCase):

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.post"
    )
    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage._get_zoom_settings"
    )
    def test_oauth_returns_access_token(self, mock_settings, mock_post):
        settings = frappe._dict(
            account_id="account-123",
            client_id="client-123",
        )

        mock_settings.return_value = (settings, "fake-secret")

        response = frappe._dict(
            status_code=200,
            json=lambda: {"access_token": "fake-token"},
        )

        mock_post.return_value = response

        token = storage.get_zoom_access_token("Test Zoom Account")

        self.assertEqual(token, "fake-token")
        mock_post.assert_called_once()

        kwargs = mock_post.call_args.kwargs

        self.assertEqual(
            kwargs["timeout"],
            storage.REQUEST_TIMEOUT,
        )

        self.assertFalse(kwargs["allow_redirects"])

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.post"
    )
    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage._get_zoom_settings"
    )
    def test_oauth_rejects_invalid_credentials(
        self,
        mock_settings,
        mock_post,
    ):
        mock_settings.return_value = (
            frappe._dict(
                account_id="account-123",
                client_id="client-123",
            ),
            "fake-secret",
        )

        mock_post.return_value = frappe._dict(
            status_code=401
        )

        with self.assertRaises(frappe.ValidationError):
            storage.get_zoom_access_token("Test Zoom Account")

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.post"
    )
    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage._get_zoom_settings"
    )
    def test_oauth_handles_connection_error(
        self,
        mock_settings,
        mock_post,
    ):
        mock_settings.return_value = (
            frappe._dict(
                account_id="account-123",
                client_id="client-123",
            ),
            "fake-secret",
        )

        mock_post.side_effect = requests.Timeout(
            "Connection timed out"
        )

        with self.assertRaises(frappe.ValidationError):
            storage.get_zoom_access_token("Test Zoom Account")

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.get"
    )
    def test_metadata_finds_recording(self, mock_get):
        live_class = frappe._dict(
            uuid="meeting-uuid",
            meeting_id="meeting-id",
        )

        recording = frappe._dict(
            zoom_file_id="file-123"
        )

        response = frappe._dict(
            status_code=200,
            json=lambda: {
                "recording_files": [
                    {
                        "id": "file-123",
                        "file_type": "MP4",
                    }
                ],
                "next_page_token": "",
            },
        )

        mock_get.return_value = response

        result = storage._get_zoom_recording_metadata(
            live_class,
            recording,
            "fake-token",
        )

        self.assertEqual(result["id"], "file-123")

        self.assertIn(
            "meeting-uuid",
            mock_get.call_args.args[0],
        )

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.get"
    )
    def test_metadata_finds_recording_on_next_page(self, mock_get):
        live_class = frappe._dict(
            uuid="meeting-uuid",
            meeting_id="meeting-id",
        )

        recording = frappe._dict(
            zoom_file_id="file-page-2"
        )

        first = frappe._dict(
            status_code=200,
            json=lambda: {
                "recording_files": [
                    {"id": "other-file"}
                ],
                "next_page_token": "page-2",
            },
        )

        second = frappe._dict(
            status_code=200,
            json=lambda: {
                "recording_files": [
                    {
                        "id": "file-page-2",
                        "file_type": "MP4",
                    }
                ],
                "next_page_token": "",
            },
        )

        mock_get.side_effect = [first, second]

        result = storage._get_zoom_recording_metadata(
            live_class,
            recording,
            "fake-token",
        )

        self.assertEqual(result["id"], "file-page-2")
        self.assertEqual(mock_get.call_count, 2)

        self.assertEqual(
            mock_get.call_args_list[1].kwargs["params"]["next_page_token"],
            "page-2",
        )

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.requests.get"
    )
    def test_metadata_rejects_repeated_page_token(self, mock_get):
        live_class = frappe._dict(
            uuid="meeting-uuid",
            meeting_id="meeting-id",
        )

        recording = frappe._dict(
            zoom_file_id="missing-file"
        )

        response = frappe._dict(
            status_code=200,
            json=lambda: {
                "recording_files": [],
                "next_page_token": "same-token",
            },
        )

        mock_get.return_value = response

        with self.assertRaises(frappe.ValidationError):
            storage._get_zoom_recording_metadata(
                live_class,
                recording,
                "fake-token",
            )

        self.assertEqual(mock_get.call_count, 2)


# ============================================================
# PRUEBAS UNITARIAS DEL ALMACENAMIENTO
# ============================================================

class TestStoreRecordingFile(unittest.TestCase):

    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.frappe.new_doc"
    )
    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.validate_upload"
    )
    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.put_blob"
    )
    @patch(
        "lms.lms.doctype.lms_class_recording.recording_storage.download_recording_stream"
    )
    def test_store_rejects_non_mp4_content(
        self,
        mock_download,
        mock_put_blob,
        mock_validate_upload,
        mock_new_doc,
    ):
        response = FakeResponse(
            200,
            content=b"not a real mp4",
        )

        mock_download.return_value = response

        mock_put_blob.return_value = frappe._dict(
            name="blob-test",
            mime_type="application/octet-stream",
            file_size=14,
        )

        recording = frappe._dict(
            name="RECORDING-TEST",
            title="Test recording",
        )

        metadata = frappe._dict(
            file_type="MP4",
            file_size=14,
            download_url="https://zoom.us/recording.mp4",
        )

        with self.assertRaises(frappe.ValidationError):
            storage.store_recording_file(
                recording,
                metadata,
                "fake-token",
            )

        self.assertTrue(response.closed)
        mock_validate_upload.assert_not_called()
        mock_new_doc.assert_not_called()


# ============================================================
# PRUEBA DE INTEGRACIÓN CON FILE BLOB Y FILE V1
# ============================================================

class TestStoreRecordingFileIntegration(BaseTestUtils):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        frappe.set_user("Administrator")

        token = frappe.generate_hash(length=8)

        # ----------------------------------------------------
        # CREAR AUTOR
        # ----------------------------------------------------

        cls.author = cls._create_user(
            f"blob-author-{token}@example.com",
            "Blob",
            "Author",
            ["Course Creator"],
        )

        # ----------------------------------------------------
        # CREAR EVALUADOR
        # ----------------------------------------------------

        cls.evaluator = cls._create_user(
            f"blob-evaluator-{token}@example.com",
            "Blob",
            "Evaluator",
            ["Batch Evaluator"],
        )

        # Registrar evaluador en Course Evaluator.
        # Necesario para que _create_batch() pueda validar
        # el enlace evaluator.
        cls._create_evaluator(cls.evaluator.name)

        # ----------------------------------------------------
        # CREAR CURSO
        # ----------------------------------------------------

        cls.course = cls._create_course(
            title=f"Blob Integration Course {token}",
            instructor=cls.author.name,
        )

        # ----------------------------------------------------
        # CREAR LOTE
        # ----------------------------------------------------

        cls.batch = cls._create_batch(
            course=cls.course.name,
            instructor=cls.author.name,
            evaluator=cls.evaluator.name,
            title=f"Blob Integration Batch {token}",
        )

        # ----------------------------------------------------
        # CREAR CLASE EN VIVO
        # ----------------------------------------------------

        cls.live_class = frappe.get_doc({
            "doctype": "LMS Live Class",
            "batch_name": cls.batch.name,
            "title": f"Blob Integration Class {token}",
            "date": frappe.utils.nowdate(),
            "time": "10:00:00",
            "duration": 60,
            "timezone": "America/Lima",
            "host": "Administrator",
            "conferencing_provider": "Zoom",
            "zoom_account": "Test Zoom Account",
            "meeting_id": f"blob-meeting-{token}",
            "uuid": f"blob-uuid-{token}",
        })

        # Evitar integraciones externas de after_insert.
        cls.live_class.set_new_name()
        cls.live_class.db_insert()

        # ----------------------------------------------------
        # CREAR GRABACIÓN
        # ----------------------------------------------------

        cls.recording = frappe.get_doc({
            "doctype": "LMS Class Recording",
            "live_class": cls.live_class.name,
            "recording_id": f"blob-recording-{token}",
            "zoom_file_id": f"blob-file-{token}",
            "title": f"Integration recording {token}",
            "file_type": "MP4",
            "status": "Available",
        })

        cls.recording.insert(ignore_permissions=True)

    def test_stores_private_blob_and_attaches_file(self):
        from frappe.storage import get_driver

        frappe.set_user("Administrator")

        # MP4 sintético para comprobar detección MIME.
        # No representa un video reproducible.
        content = (
            b"\x00\x00\x00\x18ftypisom"
            b"\x00\x00\x02\x00isomiso2"
        )

        response = FakeResponse(
            200,
            headers={
                "Content-Length": str(len(content))
            },
            content=content,
        )

        metadata = frappe._dict(
            file_type="MP4",
            file_size=len(content),
            download_url="https://zoom.us/recording.mp4",
        )

        # Simulamos solamente la descarga HTTP.
        # put_blob y la creación de File son reales.
        with patch.object(
            storage,
            "download_recording_stream",
            return_value=response,
        ):
            file_doc = storage.store_recording_file(
                self.recording,
                metadata,
                "fake-token",
            )

        # ----------------------------------------------------
        # COMPROBAR BLOB
        # ----------------------------------------------------

        driver = get_driver()

        blob = frappe.get_doc(
            "File Blob",
            file_doc.blob,
        )

        self.assertEqual(
            blob.mime_type,
            "video/mp4",
        )

        self.assertEqual(
            blob.file_size,
            len(content),
        )

        self.assertEqual(
            blob.is_private,
            1,
        )

        self.assertTrue(
            driver.exists(
                blob.key,
                is_private=True,
            )
        )

        # ----------------------------------------------------
        # COMPROBAR FILE
        # ----------------------------------------------------

        self.assertEqual(
            file_doc.doctype,
            "File",
        )

        self.assertEqual(
            file_doc.is_private,
            1,
        )

        self.assertEqual(
            file_doc.attached_to_doctype,
            "LMS Class Recording",
        )

        self.assertEqual(
            file_doc.attached_to_name,
            self.recording.name,
        )

        self.assertTrue(file_doc.file_url)

        # ----------------------------------------------------
        # COMPROBAR BANDERAS DE FILE V1
        # ----------------------------------------------------

        self.assertTrue(
            file_doc.flags.from_existing_blob
        )

        self.assertEqual(
            file_doc.flags.stored_blob,
            blob.name,
        )

        # ----------------------------------------------------
        # COMPROBAR RESPUESTA
        # ----------------------------------------------------

        self.assertTrue(response.closed)


if __name__ == "__main__":
    unittest.main()
