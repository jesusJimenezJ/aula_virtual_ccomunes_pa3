import frappe
from unittest.mock import patch

from lms.lms.test_helpers import BaseTestUtils
from lms.lms.yape import (
    approve_yape_payment,
    get_yape_payment,
    reject_yape_payment,
    submit_yape_receipt,
)


class TestYapePaymentFlow(BaseTestUtils):
    """Security and state-transition tests for Yape payments."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        suffix = frappe.generate_hash(length=8)

        cls.student = cls._create_user(
            f"yape-flow-student-{suffix}@example.com",
            "Yape",
            "Student",
            ["LMS Student"],
        ).name

        cls.other_student = cls._create_user(
            f"yape-flow-other-{suffix}@example.com",
            "Other",
            "Student",
            ["LMS Student"],
        ).name

        cls.moderator = cls._create_user(
            f"yape-flow-moderator-{suffix}@example.com",
            "Yape",
            "Moderator",
            ["Moderator"],
        ).name

        cls.course = cls._create_course(
            f"Yape Flow Test Course {suffix}",
            cls.moderator,
        ).name

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def _create_payment(self, member=None, status="Pending", received=0):
        payment = frappe.get_doc({
            "doctype": "LMS Payment",
            "member": member or self.student,
            "billing_name": "Yape Flow Test",
            "amount": 100,
            "currency": "PEN",
            "payment_for_document_type": "LMS Course",
            "payment_for_document": self.course,
            "payment_method": "Yape",
            "payment_status": status,
            "payment_received": received,
        })
        payment.insert(ignore_permissions=True, ignore_mandatory=True)
        return payment

    def _as_user(self, user):
        frappe.set_user(user)
        self.addCleanup(frappe.set_user, "Administrator")

    def test_student_cannot_read_another_users_payment(self):
        payment = self._create_payment(member=self.other_student)
        self._as_user(self.student)

        with self.assertRaises(frappe.PermissionError):
            get_yape_payment(payment.name)

    def test_student_cannot_submit_receipt_for_another_users_payment(self):
        payment = self._create_payment(member=self.other_student)
        self._as_user(self.student)

        with self.assertRaises(frappe.PermissionError):
            submit_yape_receipt(
                payment.name,
                "YAPE-TEST-OWNERSHIP",
                "/private/test-receipt.png",
            )

    def test_submit_receipt_requires_operation_number(self):
        payment = self._create_payment()
        self._as_user(self.student)

        with self.assertRaises(frappe.ValidationError):
            submit_yape_receipt(payment.name, "", "/private/test-receipt.png")

    def test_submit_receipt_rejects_duplicate_operation_number(self):
        payment = self._create_payment()
        self._as_user(self.student)

        with patch(
            "lms.lms.yape.frappe.db.exists",
            return_value="another-payment",
        ):
            with self.assertRaises(frappe.ValidationError):
                submit_yape_receipt(
                    payment.name,
                    "YAPE-DUPLICATE-001",
                    "/private/test-receipt.png",
                )

    def test_submit_receipt_requires_private_file_owned_by_student(self):
        payment = self._create_payment()
        self._as_user(self.student)

        with patch("lms.lms.yape.frappe.db.exists", return_value=None), patch(
            "lms.lms.yape.frappe.db.get_value",
            return_value=None,
        ):
            with self.assertRaises(frappe.ValidationError):
                submit_yape_receipt(
                    payment.name,
                    "YAPE-FILE-001",
                    "/private/not-owned.png",
                )

    def test_submit_receipt_updates_payment_when_file_is_valid(self):
        payment = self._create_payment()
        self._as_user(self.student)

        private_file = frappe._dict(
            name="test-private-file",
            is_private=1,
        )

        with patch("lms.lms.yape.frappe.db.exists", return_value=None), patch(
            "lms.lms.yape.frappe.db.get_value",
            return_value=private_file,
        ), patch("lms.lms.yape.frappe.db.set_value") as set_value:
            result = submit_yape_receipt(
                payment.name,
                "YAPE-VALID-001",
                "/private/test-receipt.png",
            )

        self.assertTrue(result["success"])
        self.assertEqual(result["payment_status"], "Submitted")
        self.assertTrue(set_value.called)

    def test_student_cannot_approve_payment(self):
        payment = self._create_payment(status="Submitted")
        self._as_user(self.student)

        with self.assertRaises(frappe.PermissionError):
            approve_yape_payment(payment.name)

    def test_moderator_can_approve_submitted_payment(self):
        payment = self._create_payment(status="Submitted")
        payment.yape_operation_number = "YAPE-APPROVE-001"
        payment.payment_receipt = "/private/test-receipt.png"
        payment.save(ignore_permissions=True)

        self._as_user(self.moderator)

        with patch("lms.lms.yape.complete_enrollment") as complete:
            result = approve_yape_payment(payment.name)

        self.assertTrue(result["success"])
        self.assertEqual(result["payment_status"], "Approved")
        complete.assert_called_once_with(
            payment.name,
            "LMS Course",
            self.course,
        )

    def test_approved_payment_cannot_be_rejected(self):
        payment = self._create_payment(status="Approved", received=1)
        self._as_user(self.moderator)

        with self.assertRaises(frappe.ValidationError):
            reject_yape_payment(payment.name, "No corresponde")

    def test_rejection_requires_reason(self):
        payment = self._create_payment(status="Submitted")
        self._as_user(self.moderator)

        with self.assertRaises(frappe.ValidationError):
            reject_yape_payment(payment.name, "   ")

    def test_moderator_can_reject_submitted_payment(self):
        payment = self._create_payment(status="Submitted")
        self._as_user(self.moderator)

        result = reject_yape_payment(payment.name, "Comprobante ilegible")

        self.assertTrue(result["success"])
        self.assertEqual(result["payment_status"], "Rejected")
        self.assertEqual(
            frappe.db.get_value(
                "LMS Payment",
                payment.name,
                "payment_admin_notes",
            ),
            "Comprobante ilegible",
        )

