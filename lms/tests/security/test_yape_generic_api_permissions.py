import frappe
from frappe import client

from lms.lms.test_helpers import BaseTestUtils


class TestYapeGenericAPIPermissions(BaseTestUtils):
    """Moderator must not access LMS Payment through generic Frappe APIs."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        suffix = frappe.generate_hash(length=8)

        cls.student = cls._create_user(
            f"yape-api-student-{suffix}@example.com",
            "Yape",
            "API Student",
            ["LMS Student"],
        ).name

        cls.moderator = cls._create_user(
            f"yape-api-moderator-{suffix}@example.com",
            "Yape",
            "API Moderator",
            ["Moderator"],
        ).name

        cls.course = cls._create_course(
            f"Yape Generic API Test Course {suffix}",
            cls.moderator,
        ).name

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def _create_payment(self):
        payment = frappe.get_doc({
            "doctype": "LMS Payment",
            "member": self.student,
            "billing_name": "Original Yape API Test",
            "amount": 100,
            "currency": "PEN",
            "payment_for_document_type": "LMS Course",
            "payment_for_document": self.course,
            "payment_method": "Yape",
            "payment_status": "Submitted",
            "payment_received": 0,
        })
        payment.insert(ignore_permissions=True, ignore_mandatory=True)
        return payment

    def _as_moderator(self):
        frappe.set_user(self.moderator)
        self.addCleanup(frappe.set_user, "Administrator")

    def test_moderator_cannot_get_payment(self):
        payment = self._create_payment()
        self._as_moderator()

        with self.assertRaises(frappe.PermissionError):
            client.get("LMS Payment", payment.name)

    def test_moderator_cannot_get_payment_value(self):
        payment = self._create_payment()
        self._as_moderator()

        with self.assertRaises(frappe.PermissionError):
            client.get_value(
                "LMS Payment",
                "name",
                filters={"name": payment.name},
            )

    def test_moderator_cannot_list_payments(self):
        payment = self._create_payment()
        self._as_moderator()

        try:
            result = client.get_list(
                "LMS Payment",
                fields=["name"],
                filters={"name": payment.name},
            )
        except frappe.PermissionError:
            return

        returned_names = {
            row.name if hasattr(row, "name") else row["name"]
            for row in result
        }
        self.assertNotIn(payment.name, returned_names)

    def test_moderator_cannot_update_payment_with_set_value(self):
        payment = self._create_payment()
        self._as_moderator()

        with self.assertRaises(frappe.PermissionError):
            client.set_value(
                "LMS Payment",
                payment.name,
                "billing_name",
                "Modified by Moderator",
            )

        self.assertEqual(
            frappe.db.get_value("LMS Payment", payment.name, "billing_name"),
            "Original Yape API Test",
        )

    def test_moderator_cannot_save_payment(self):
        payment = self._create_payment()
        self._as_moderator()

        with self.assertRaises(frappe.PermissionError):
            client.save({
                "doctype": "LMS Payment",
                "name": payment.name,
                "billing_name": "Modified through save",
            })

        self.assertEqual(
            frappe.db.get_value("LMS Payment", payment.name, "billing_name"),
            "Original Yape API Test",
        )

    def test_moderator_cannot_bulk_update_payment(self):
        payment = self._create_payment()
        self._as_moderator()

        result = client.bulk_update([{
            "doctype": "LMS Payment",
            "docname": payment.name,
            "billing_name": "Modified through bulk update",
        }])

        self.assertEqual(len(result["failed_docs"]), 1)
        self.assertEqual(
            frappe.db.get_value("LMS Payment", payment.name, "billing_name"),
            "Original Yape API Test",
        )

    def test_moderator_cannot_insert_payment(self):
        self._as_moderator()

        payload = {
            "doctype": "LMS Payment",
            "member": self.student,
            "billing_name": "Unauthorized insert",
            "amount": 100,
            "currency": "PEN",
            "payment_for_document_type": "LMS Course",
            "payment_for_document": self.course,
            "payment_method": "Yape",
        }

        with self.assertRaises(frappe.PermissionError):
            client.insert(payload)

    def test_moderator_cannot_insert_many_payments(self):
        self._as_moderator()

        payload = [{
            "doctype": "LMS Payment",
            "member": self.student,
            "billing_name": "Unauthorized bulk insert",
            "amount": 100,
            "currency": "PEN",
            "payment_for_document_type": "LMS Course",
            "payment_for_document": self.course,
            "payment_method": "Yape",
        }]

        with self.assertRaises(frappe.PermissionError):
            client.insert_many(payload)

    def test_moderator_cannot_delete_payment(self):
        payment = self._create_payment()
        self._as_moderator()

        with self.assertRaises(frappe.PermissionError):
            client.delete("LMS Payment", payment.name)

        self.assertTrue(frappe.db.exists("LMS Payment", payment.name))

    def test_moderator_cannot_rename_payment(self):
        payment = self._create_payment()
        new_name = f"{payment.name}-RENAMED"
        self._as_moderator()

        with self.assertRaises(frappe.ValidationError):
            client.rename_doc("LMS Payment", payment.name, new_name)

        self.assertTrue(frappe.db.exists("LMS Payment", payment.name))
        self.assertFalse(frappe.db.exists("LMS Payment", new_name))

    def test_moderator_cannot_count_payments(self):
        self._create_payment()
        self._as_moderator()

        with self.assertRaises(frappe.PermissionError):
            client.get_count("LMS Payment")

    def test_moderator_permission_api_reports_no_access(self):
        payment = self._create_payment()
        self._as_moderator()

        result = client.has_permission(
            "LMS Payment",
            payment.name,
            "read",
        )

        self.assertFalse(result["has_permission"])

    def test_moderator_cannot_export_payments(self):
        self._as_moderator()

        self.assertFalse(
            frappe.permissions.can_export("LMS Payment")
        )
