import frappe

from lms.lms.test_helpers import BaseTestUtils
from lms.lms.yape import get_pending_yape_payments


class TestYapePendingPayments(BaseTestUtils):
    """Authorization, filtering and pagination for pending Yape payments."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        suffix = frappe.generate_hash(length=8)

        cls.student = cls._create_user(
            f"yape-student-{suffix}@example.com",
            "Yape",
            "Student",
            ["LMS Student"],
        ).name

        cls.moderator = cls._create_user(
            f"yape-moderator-{suffix}@example.com",
            "Yape",
            "Moderator",
            ["Moderator"],
        ).name

        cls.instructor = cls._create_user(
            f"yape-instructor-{suffix}@example.com",
            "Yape",
            "Instructor",
            ["Course Creator"],
        ).name

        cls.course = cls._create_course(
            f"Yape Test Course {suffix}",
            cls.instructor,
        ).name

    def _create_payment(
        self,
        payment_method="Yape",
        payment_status="Submitted",
        payment_received=0,
    ):
        payment = frappe.get_doc({
            "doctype": "LMS Payment",
            "member": self.student,
            "billing_name": "Yape Test Student",
            "amount": 100,
            "currency": "INR",
            "payment_for_document_type": "LMS Course",
            "payment_for_document": self.course,
            "payment_method": payment_method,
            "payment_status": payment_status,
            "payment_received": payment_received,
        })

        payment.insert(ignore_mandatory=True)
        return payment.name

    def _as_user(self, user):
        frappe.set_user(user)
        self.addCleanup(frappe.set_user, "Administrator")

    def test_student_cannot_list_pending_payments(self):
        self._as_user(self.student)

        with self.assertRaises(frappe.PermissionError):
            get_pending_yape_payments()

    def test_moderator_sees_only_pending_unreceived_yape_payments(self):
        expected = self._create_payment(
            payment_method="Yape",
            payment_status="Submitted",
            payment_received=0,
        )

        gateway = self._create_payment(
            payment_method="Gateway",
            payment_status="Submitted",
            payment_received=0,
        )

        approved = self._create_payment(
            payment_method="Yape",
            payment_status="Approved",
            payment_received=1,
        )

        not_submitted = self._create_payment(
            payment_method="Yape",
            payment_status="Pending",
            payment_received=0,
        )

        self._as_user(self.moderator)
        result = get_pending_yape_payments()

        returned_names = {row.name for row in result["data"]}

        self.assertIn(expected, returned_names)
        self.assertNotIn(gateway, returned_names)
        self.assertNotIn(approved, returned_names)
        self.assertNotIn(not_submitted, returned_names)
        self.assertEqual(result["pagination"]["start"], 0)
        self.assertEqual(result["pagination"]["page_length"], 50)
        self.assertFalse(result["pagination"]["has_more"])

    def test_pagination_reports_more_results_correctly(self):
        from unittest.mock import patch

        rows = [
            frappe._dict(name="YAPE-PAGE-1"),
            frappe._dict(name="YAPE-PAGE-2"),
            frappe._dict(name="YAPE-PAGE-3"),
        ]

        self._as_user(self.moderator)

        with patch(
            "lms.lms.yape.frappe.get_all",
            side_effect=[rows, rows[2:]],
        ) as get_all:
            first_page = get_pending_yape_payments(
                start=0,
                page_length=2,
            )

            second_page = get_pending_yape_payments(
                start=2,
                page_length=2,
            )

        self.assertEqual(
            [row.name for row in first_page["data"]],
            ["YAPE-PAGE-1", "YAPE-PAGE-2"],
        )
        self.assertEqual(
            [row.name for row in second_page["data"]],
            ["YAPE-PAGE-3"],
        )
        self.assertTrue(first_page["pagination"]["has_more"])
        self.assertFalse(second_page["pagination"]["has_more"])

        self.assertEqual(get_all.call_args_list[0].kwargs["limit"], 3)
        self.assertEqual(get_all.call_args_list[1].kwargs["limit"], 3)
