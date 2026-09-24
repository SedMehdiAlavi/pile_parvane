from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from crm.models import Lead, Parent
from organizations.models import Organization


class GlobalSearchAPITests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="مرکز یک",
            slug="center-one",
            phone="02111111111",
            email="one@example.com",
        )
        self.other_organization = Organization.objects.create(
            name="مرکز دو",
            slug="center-two",
            phone="02122222222",
            email="two@example.com",
        )

        self.user = User.objects.create_user(
            username="operator",
            password="test-password",
            email="operator@example.com",
            mobile="09120000001",
            organization=self.organization,
        )

        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = reverse("core-api:global-search")

    def grant(self, *permission_names):
        permissions = []
        for permission_name in permission_names:
            app_label, codename = permission_name.split(".", 1)
            permissions.append(
                Permission.objects.get(
                    content_type__app_label=app_label,
                    codename=codename,
                )
            )
        self.user.user_permissions.add(*permissions)
        self.user = User.objects.get(pk=self.user.pk)
        self.client.force_authenticate(self.user)

    def test_search_requires_authentication(self):
        client = APIClient()
        response = client.get(self.url, {"q": "علی"})
        self.assertIn(response.status_code, {401, 403})

    def test_search_is_scoped_to_user_organization(self):
        self.grant("crm.view_parent")

        local_parent = Parent.objects.create(
            organization=self.organization,
            name="علی رضایی",
            phone="09121234567",
        )
        Parent.objects.create(
            organization=self.other_organization,
            name="علی رضایی مرکز دیگر",
            phone="09121234568",
        )

        response = self.client.get(
            self.url,
            {"q": "علی", "category": "people"},
        )

        self.assertEqual(response.status_code, 200)
        parent_results = [
            item
            for item in response.data["results"]
            if item["type"] == "parent"
        ]
        self.assertEqual(
            [item["id"] for item in parent_results],
            [local_parent.id],
        )

    def test_search_does_not_return_modules_without_permission(self):
        self.grant("crm.view_parent")

        Lead.objects.create(
            organization=self.organization,
            full_name="لید محرمانه",
            mobile="09120000002",
            source=Lead.Source.PHONE,
        )

        response = self.client.get(
            self.url,
            {"q": "محرمانه"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])

    def test_category_filter_only_returns_selected_group(self):
        self.grant(
            "crm.view_parent",
            "crm.view_lead",
        )

        Parent.objects.create(
            organization=self.organization,
            name="مشترک نمونه",
            phone="09120000003",
        )
        lead = Lead.objects.create(
            organization=self.organization,
            full_name="مشترک نمونه لید",
            mobile="09120000004",
            source=Lead.Source.PHONE,
        )

        response = self.client.get(
            self.url,
            {"q": "مشترک", "category": "crm"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["results"])
        self.assertEqual(
            {item["group"] for item in response.data["results"]},
            {"crm"},
        )
        self.assertIn(
            lead.id,
            [
                item["id"]
                for item in response.data["results"]
                if item["type"] == "lead"
            ],
        )

    def test_persian_digits_match_ascii_phone(self):
        self.grant("crm.view_parent")

        parent = Parent.objects.create(
            organization=self.organization,
            name="والد شماره فارسی",
            phone="09123456789",
        )

        response = self.client.get(
            self.url,
            {"q": "۰۹۱۲۳۴۵۶۷۸۹", "category": "people"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            parent.id,
            [
                item["id"]
                for item in response.data["results"]
                if item["type"] == "parent"
            ],
        )


class HealthCheckTests(TestCase):
    def test_health_check_reports_database_ready(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
