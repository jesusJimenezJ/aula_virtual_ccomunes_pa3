# Copyright (c) 2026
# See license.txt

"""Security tests for LMS Course document attachments."""

import os
from io import BytesIO

from pypdf import PdfWriter

import frappe

from lms.lms.test_helpers import BaseTestUtils


class TestCourseDocumentAttachmentPermissions(BaseTestUtils):
        @classmethod
        def setUpClass(cls):
                super().setUpClass()
                frappe.set_user("Administrator")

                cls.hash = frappe.generate_hash(length=8).lower()

                cls.author = cls._create_user(
                        f"doc-author-{cls.hash}@example.com",
                        "Course",
                        "Author",
                        ["Course Creator"],
                )

                cls.outsider = cls._create_user(
                        f"doc-outsider-{cls.hash}@example.com",
                        "Course",
                        "Outsider",
                        ["Course Creator"],
                )

                cls.course = cls._create_course(
                        title=f"Document Permission Course {cls.hash}",
                        instructor=cls.author.name,
                )

        def _create_file(self, fieldname):
                pdf_buffer = BytesIO()
                pdf_writer = PdfWriter()
                pdf_writer.add_blank_page(width=72, height=72)
                pdf_writer.write(pdf_buffer)

                file = frappe.get_doc(
                        {
                                "doctype": "File",
                                "file_name": f"{fieldname}-{self.hash}.pdf",
                                "content": pdf_buffer.getvalue(),
                                "is_private": 0,
                                "attached_to_doctype": "LMS Course",
                                "attached_to_name": self.course.name,
                                "attached_to_field": fieldname,
                        }
                )

                file.insert()
                self.addCleanup(self._remove_file_from_disk, file.get_full_path())
                return file

        @staticmethod
        def _remove_file_from_disk(path):
                if os.path.exists(path):
                        os.remove(path)

        def _as_user(self, user, callback):
                frappe.set_user(user)
                try:
                        return callback()
                finally:
                        frappe.set_user("Administrator")

        def test_instructor_can_attach_syllabus_to_own_course(self):
                file = self._as_user(
                        self.author.name,
                        lambda: self._create_file("syllabus_pdf"),
                )

                stored = frappe.db.get_value(
                        "File",
                        file.name,
                        [
                                "attached_to_doctype",
                                "attached_to_name",
                                "attached_to_field",
                        ],
                        as_dict=True,
                )

                self.assertEqual(stored.attached_to_doctype, "LMS Course")
                self.assertEqual(stored.attached_to_name, self.course.name)
                self.assertEqual(stored.attached_to_field, "syllabus_pdf")

        def test_other_course_creator_cannot_attach_schedule_to_another_course(self):
                with self.assertRaises(frappe.PermissionError):
                        self._as_user(
                                self.outsider.name,
                                lambda: self._create_file("schedule_pdf"),
                        )

                self.assertFalse(
                        frappe.db.exists(
                                "File",
                                {
                                        "attached_to_doctype": "LMS Course",
                                        "attached_to_name": self.course.name,
                                        "attached_to_field": "schedule_pdf",
                                        "file_name": f"schedule_pdf-{self.hash}.pdf",
                                },
                        )
                )
