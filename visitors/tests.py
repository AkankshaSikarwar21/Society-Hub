from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from society.models import Society, Flat

from .models import Visitor


class VisitorPermissionTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("visitor-admin", password="StrongPass123!", role=User.Role.ADMIN)
        self.other_admin = User.objects.create_user("other-visitor-admin", password="StrongPass123!", role=User.Role.ADMIN)
        self.resident = User.objects.create_user("visitor-resident", password="StrongPass123!", role=User.Role.RESIDENT)
        self.other_resident = User.objects.create_user("other-visitor-resident", password="StrongPass123!", role=User.Role.RESIDENT)

        self.society = Society.objects.create(name="A Society", address="A Road", city="Pune", state="Maharashtra", pincode="411001", administrator=self.admin)
        self.other_society = Society.objects.create(name="B Society", address="B Road", city="Mumbai", state="Maharashtra", pincode="400001", administrator=self.other_admin)
        self.flat = Flat.objects.create(society=self.society, block="A", flat_number="101")
        self.flat.residents.add(self.resident)
        self.other_flat = Flat.objects.create(society=self.other_society, block="B", flat_number="202")
        self.other_flat.residents.add(self.other_resident)

        self.visitor = Visitor.objects.create(
            visitor_name="Own Visitor",
            phone="1234567890",
            flat=self.flat,
            purpose="Delivery",
            status=Visitor.Status.PENDING,
        )
        self.other_visitor = Visitor.objects.create(
            visitor_name="Foreign Visitor",
            phone="0987654321",
            flat=self.other_flat,
            purpose="Delivery",
            status=Visitor.Status.PENDING,
        )

    def test_resident_list_contains_only_assigned_flat_visitors(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("visitors:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Own Visitor")
        self.assertNotContains(response, "Foreign Visitor")

    def test_admin_cannot_manage_visitor_from_another_society(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("visitors:approve", args=[self.other_visitor.pk]))
        self.assertEqual(response.status_code, 302)
        self.other_visitor.refresh_from_db()
        self.assertEqual(self.other_visitor.status, Visitor.Status.PENDING)

    def test_resident_cannot_register_visitor_for_other_flat(self):
        self.client.force_login(self.resident)
        response = self.client.post(reverse("visitors:register"), {
            "visitor_name": "Unauthorized Visitor",
            "phone": "1111111111",
            "flat": self.other_flat.pk,
            "purpose": "Unauthorized",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Visitor.objects.filter(visitor_name="Unauthorized Visitor").exists())

    def test_combined_search_status_url_returns_filtered_results(self):
        self.visitor.visitor_name = "MILI"
        self.visitor.status = Visitor.Status.CHECKED_IN
        self.visitor.save()
        self.client.force_login(self.resident)
        response = self.client.get(reverse("visitors:list"), {
            "search": "MILI",
            "status": Visitor.Status.CHECKED_IN,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MILI")

    def test_pagination_preserves_search_and_status_filters(self):
        for index in range(12):
            Visitor.objects.create(
                visitor_name=f"MILI{index}",
                phone="1234567890",
                flat=self.flat,
                purpose="Test",
                status=Visitor.Status.CHECKED_IN,
            )
        self.client.force_login(self.resident)
        response = self.client.get(reverse("visitors:list"), {
            "search": "MILI",
            "status": Visitor.Status.CHECKED_IN,
            "page": 2,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "of")

    def test_security_list_and_action_are_scoped_to_assigned_societies(self):
        security = User.objects.create_user(
            "visitor-security",
            password="StrongPass123!",
            role=User.Role.SECURITY,
        )
        security.assigned_societies.add(self.society)

        self.client.force_login(security)
        response = self.client.get(reverse("visitors:list"))
        self.assertContains(response, "Own Visitor")
        self.assertNotContains(response, "Foreign Visitor")

        response = self.client.post(reverse("visitors:approve", args=[self.other_visitor.pk]))
        self.assertEqual(response.status_code, 302)
        self.other_visitor.refresh_from_db()
        self.assertEqual(self.other_visitor.status, Visitor.Status.PENDING)
