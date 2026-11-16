
import frappe

from lms.lms.test_helpers import BaseTestUtils


class TestClassRecordingScope(BaseTestUtils):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        token = frappe.generate_hash(length=8)

        # ====================================================
        # CREAR USUARIOS
        # ====================================================

        cls.author = cls._create_user(
            f"recording-author-{token}@example.com",
            "Recording",
            "Author",
            ["Course Creator"],
        )

        cls.outsider = cls._create_user(
            f"recording-outsider-{token}@example.com",
            "Recording",
            "Outsider",
            ["Course Creator"],
        )

        cls.evaluator = cls._create_user(
            f"recording-evaluator-{token}@example.com",
            "Recording",
            "Evaluator",
            ["Batch Evaluator"],
        )

        cls.other_evaluator = cls._create_user(
            f"recording-evaluator-other-{token}@example.com",
            "Recording",
            "Other Evaluator",
            ["Batch Evaluator"],
        )

        cls.student = cls._create_user(
            f"recording-student-{token}@example.com",
            "Recording",
            "Student",
            ["LMS Student"],
        )

        cls.other_student = cls._create_user(
            f"recording-other-student-{token}@example.com",
            "Recording",
            "Other Student",
            ["LMS Student"],
        )

        # ====================================================
        # REGISTRAR EVALUADORES
        # ====================================================

        cls._create_evaluator(cls.evaluator.name)
        cls._create_evaluator(cls.other_evaluator.name)

        # ====================================================
        # CREAR CURSO
        # ====================================================

        cls.course = cls._create_course(
            title=f"Recording Course {token}",
            instructor=cls.author.name,
        )

        # ====================================================
        # CREAR LOTES
        # ====================================================

        cls.batch_a = cls._create_batch(
            course=cls.course.name,
            instructor=cls.author.name,
            evaluator=cls.evaluator.name,
            title=f"Recording Batch A {token}",
        )

        cls.batch_b = cls._create_batch(
            course=cls.course.name,
            instructor=cls.outsider.name,
            evaluator=cls.other_evaluator.name,
            title=f"Recording Batch B {token}",
        )

        # ====================================================
        # INSCRIBIR ESTUDIANTES
        # ====================================================

        cls._create_batch_enrollment(
            cls.student.name,
            cls.batch_a.name,
        )

        cls._create_batch_enrollment(
            cls.other_student.name,
            cls.batch_b.name,
        )

        # ====================================================
        # CREAR CLASES EN VIVO
        # ====================================================

        cls.live_class_a = cls._create_zoom_live_class(
            cls.batch_a.name,
            f"Recording Class A {token}",
        )

        cls.live_class_b = cls._create_zoom_live_class(
            cls.batch_b.name,
            f"Recording Class B {token}",
        )

        # ====================================================
        # CREAR GRABACIONES
        # ====================================================

        cls.recording_a = cls._create_recording(
            cls.live_class_a,
            f"zoom-recording-a-{token}",
        )

        cls.recording_b = cls._create_recording(
            cls.live_class_b,
            f"zoom-recording-b-{token}",
        )

    # ========================================================
    # MÉTODOS AUXILIARES
    # ========================================================

    @classmethod
    def _create_zoom_live_class(cls, batch, title):
        doc = frappe.get_doc({
            "doctype": "LMS Live Class",
            "batch_name": batch,
            "title": title,
            "date": frappe.utils.nowdate(),
            "time": "10:00:00",
            "duration": 60,
            "timezone": "America/Lima",
            "host": "Administrator",
            "conferencing_provider": "Zoom",
            "zoom_account": "Test Zoom Account",
        })

        # Evita after_insert y las integraciones externas.
        doc.set_new_name()
        doc.db_insert()

        return doc.name

    @classmethod
    def _create_recording(cls, live_class, recording_id):
        doc = frappe.get_doc({
            "doctype": "LMS Class Recording",
            "live_class": live_class,
            "recording_id": recording_id,
            "title": f"Test Recording {recording_id}",
            "status": "Available",
            "zoom_file_id": f"file-{recording_id}",
        })

        doc.insert(ignore_permissions=True)

        return doc.name

    def _as(self, user, callback):
        frappe.set_user(user)

        try:
            return callback()
        finally:
            frappe.set_user("Administrator")

    def _can_read(self, user, recording):
        doc = frappe.get_doc(
            "LMS Class Recording",
            recording,
        )

        return frappe.has_permission(
            "LMS Class Recording",
            "read",
            doc=doc,
            user=user,
        )

    def _can_write(self, user, recording):
        doc = frappe.get_doc(
            "LMS Class Recording",
            recording,
        )

        return frappe.has_permission(
            "LMS Class Recording",
            "write",
            doc=doc,
            user=user,
        )

    def _listed(self, user):
        return self._as(
            user,
            lambda: frappe.get_list(
                "LMS Class Recording",
                pluck="name",
                limit_page_length=0,
            ),
        )

    # ========================================================
    # PRUEBAS DE LECTURA INDIVIDUAL
    # ========================================================

    def test_enrolled_student_can_read_recording(self):
        self.assertTrue(
            self._can_read(
                self.student.name,
                self.recording_a,
            )
        )

    def test_student_from_another_batch_cannot_read_recording(self):
        self.assertFalse(
            self._can_read(
                self.student.name,
                self.recording_b,
            )
        )

    def test_instructor_can_read_own_batch_recording(self):
        self.assertTrue(
            self._can_read(
                self.author.name,
                self.recording_a,
            )
        )

    def test_instructor_cannot_read_another_authors_recording(self):
        self.assertFalse(
            self._can_read(
                self.author.name,
                self.recording_b,
            )
        )

    def test_evaluator_can_read_assigned_batch_recording(self):
        self.assertTrue(
            self._can_read(
                self.evaluator.name,
                self.recording_a,
            )
        )

    def test_evaluator_cannot_read_unassigned_batch_recording(self):
        self.assertFalse(
            self._can_read(
                self.evaluator.name,
                self.recording_b,
            )
        )

    # ========================================================
    # PRUEBAS DE FILTRADO DE LISTADOS
    # ========================================================

    def test_student_recording_list_is_filtered_by_batch(self):
        listed = self._listed(self.student.name)

        self.assertIn(self.recording_a, listed)
        self.assertNotIn(self.recording_b, listed)

    def test_instructor_recording_list_is_filtered_by_authorization(self):
        listed = self._listed(self.author.name)

        self.assertIn(self.recording_a, listed)
        self.assertNotIn(self.recording_b, listed)

    def test_evaluator_recording_list_is_filtered_by_assignment(self):
        listed = self._listed(self.evaluator.name)

        self.assertIn(self.recording_a, listed)
        self.assertNotIn(self.recording_b, listed)

    # ========================================================
    # PRUEBAS DE ESCRITURA
    # ========================================================

    def test_instructor_can_write_own_batch_recording(self):
        self.assertTrue(
            self._can_write(
                self.author.name,
                self.recording_a,
            )
        )

    def test_evaluator_can_write_assigned_batch_recording(self):
        self.assertTrue(
            self._can_write(
                self.evaluator.name,
                self.recording_a,
            )
        )

    def test_outsider_cannot_write_another_batch_recording(self):
        self.assertFalse(
            self._can_write(
                self.outsider.name,
                self.recording_a,
            )
        )


if __name__ == "__main__":
    unittest.main()
