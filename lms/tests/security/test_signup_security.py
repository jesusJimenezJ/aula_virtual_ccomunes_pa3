from unittest.mock import patch

import frappe
from frappe.core.doctype.user.user import User
from frappe.exceptions import DuplicateEntryError, InvalidEmailAddressError, ValidationError

from lms.lms import user as user_module
from lms.lms.test_helpers import BaseTestUtils


class TestSignupSecurity(BaseTestUtils):
    """Security regression tests for the public LMS signup endpoint."""

    def _signup(self, email, full_name="Signup Test", **kwargs):
        """Run signup without sending real email or performing IP geolocation."""
        with (
            patch.object(user_module, "is_signup_disabled", return_value=False),
            patch.object(frappe.db, "get_creation_count", return_value=0),
            patch.object(User, "send_welcome_mail_to_user"),
            patch.object(user_module, "set_country_from_ip"),
        ):
            return user_module.sign_up(email, full_name, **kwargs)

    def test_valid_signup_creates_website_user(self):
        email = f"signup-{frappe.generate_hash(length=8)}@example.com"

        self._signup(f"  {email.upper()}  ", "  Signup Student  ")

        user = frappe.get_doc("User", email)
        self.assertEqual(user.user_type, "Website User")
        self.assertEqual(user.enabled, 1)
        self.assertEqual(user.first_name, "Signup Student")

    def test_invalid_email_is_rejected(self):
        with self.assertRaises(InvalidEmailAddressError):
            self._signup("invalid-email", "Invalid Email")

    def test_empty_email_or_name_is_rejected(self):
        with self.assertRaises(ValidationError):
            self._signup("", "Valid Name")

        with self.assertRaises(ValidationError):
            self._signup("valid-name@example.com", "   ")

    def test_duplicate_email_does_not_create_another_user(self):
        email = f"signup-duplicate-{frappe.generate_hash(length=8)}@example.com"
        self._create_user(email, "Existing", "User", ["LMS Student"])

        result = self._signup(email, "Another User")

        self.assertEqual(result[0], 0)
        self.assertEqual(frappe.db.count("User", {"email": email}), 1)

    def test_enabled_existing_account_returns_generic_message(self):
        email = f"signup-enabled-{frappe.generate_hash(length=8)}@example.com"
        self._create_user(email, "Existing", "Enabled", ["LMS Student"])

        result = self._signup(email, "Another User")

        self.assertEqual(result[0], 0)
        self.assertEqual(result[1], "Already Registered")

    def test_disabled_existing_account_returns_same_generic_message(self):
        email = f"signup-disabled-existing-{frappe.generate_hash(length=8)}@example.com"
        self._create_user(email, "Existing", "Disabled", ["LMS Student"])
        frappe.db.set_value("User", email, "enabled", 0)

        result = self._signup(email, "Another User")

        self.assertEqual(result[0], 0)
        self.assertEqual(result[1], "Already Registered")

    def test_disabled_signup_is_rejected(self):
        with patch.object(user_module, "is_signup_disabled", return_value=True):
            with self.assertRaises(ValidationError):
                user_module.sign_up(
                    f"signup-disabled-{frappe.generate_hash(length=8)}@example.com",
                    "Disabled Signup",
                )

    def test_terms_must_be_accepted_when_custom_content_exists(self):
        frappe.db.set_single_value(
            "LMS Settings", "custom_signup_content", "<p>Terms and conditions</p>"
        )

        with self.assertRaises(ValidationError):
            self._signup(
                f"signup-terms-{frappe.generate_hash(length=8)}@example.com",
                "Terms User",
                verify_terms=False,
            )

    def test_invalid_user_category_is_rejected_when_enabled(self):
        frappe.db.set_single_value("LMS Settings", "user_category", 1)

        with self.assertRaises(ValidationError):
            self._signup(
                f"signup-category-{frappe.generate_hash(length=8)}@example.com",
                "Category User",
                user_category="System Manager",
            )

    def test_category_is_not_saved_when_category_setting_is_disabled(self):
        frappe.db.set_single_value("LMS Settings", "user_category", 0)
        email = f"signup-no-category-{frappe.generate_hash(length=8)}@example.com"

        self._signup(email, "No Category", user_category="Student")

        self.assertEqual(frappe.db.get_value("User", email, "user_category"), "")

    def test_website_signup_receives_lms_student_role(self):
        email = f"signup-role-{frappe.generate_hash(length=8)}@example.com"

        self._signup(email, "Role Student")

        user = frappe.get_doc("User", email)
        roles = {row.role for row in user.roles}

        self.assertIn("LMS Student", roles)
        self.assertNotIn("System Manager", roles)
        self.assertNotIn("Administrator", roles)

    def test_signup_does_not_accept_privileged_role_argument(self):
        email = f"signup-escalation-{frappe.generate_hash(length=8)}@example.com"

        with self.assertRaises(TypeError):
            self._signup(email, "Escalation Attempt", role="System Manager")

        self.assertFalse(frappe.db.exists("User", email))

    def test_signup_limit_returns_http_429(self):
        limit = 5
        email = f"signup-limit-{frappe.generate_hash(length=8)}@example.com"
        previous_response = frappe.local.response

        try:
            frappe.local.response = {}

            with (
                patch.object(user_module, "is_signup_disabled", return_value=False),
                patch.object(frappe, "get_system_settings", return_value=limit),
                patch.object(frappe.db, "get_creation_count", return_value=limit),
            ):
                user_module.sign_up(email, "Rate Limited User")

            self.assertEqual(
                frappe.local.response.get("http_status_code"), 429
            )
            self.assertFalse(frappe.db.exists("User", email))
        finally:
            frappe.local.response = previous_response

    def test_duplicate_entry_race_is_handled_without_creating_user(self):
        email = f"signup-race-{frappe.generate_hash(length=8)}@example.com"

        with (
            patch.object(User, "insert", side_effect=DuplicateEntryError),
            patch.object(frappe.db, "rollback"),
            patch.object(user_module, "is_signup_disabled", return_value=False),
            patch.object(frappe.db, "get_creation_count", return_value=0),
        ):
            result = user_module.sign_up(email, "Race User")

        self.assertEqual(result[0], 0)
        self.assertFalse(frappe.db.exists("User", email))
