from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Society, Flat


class SocietyManagementTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser("society-owner", "owner@example.com", "Pass1234!")
        self.admin = User.objects.create_user("society-admin", password="Pass1234!", role=User.Role.ADMIN)
        self.resident = User.objects.create_user("flat-resident", password="Pass1234!", role=User.Role.RESIDENT)
        self.other_resident = User.objects.create_user("other-resident", password="Pass1234!", role=User.Role.RESIDENT)

        self.society = Society.objects.create(
            name="Green Heights",
            address="25 Garden Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            administrator=self.admin,
        )
        self.flat = Flat.objects.create(
            society=self.society,
            block="A",
            flat_number="101",
            floor=1,
            area_sqft=950,
        )

    def test_society_list_is_available_to_authenticated_user(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("society:list"))
        self.assertEqual(response.status_code, 200)

    def test_superuser_can_create_society(self):
        self.client.force_login(self.superuser)
        response = self.client.post(reverse("society:create"), {
            "name": "Blue Meadows",
            "address": "50 Lake Road",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400001",
            "administrator": self.admin.pk,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Society.objects.filter(name="Blue Meadows").exists())

    def test_regular_admin_cannot_create_society(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("society:create"))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_create_flat_for_managed_society(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("society:flat_create", args=[self.society.pk]), {
            "society": self.society.pk,
            "block": "b",
            "flat_number": "102",
            "floor": 1,
            "area_sqft": 900,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Flat.objects.filter(society=self.society, block="B", flat_number="102").exists())

    def test_admin_can_assign_residents_to_flat(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("society:resident_assignment", args=[self.flat.pk]), {
            "residents": [self.resident.pk, self.other_resident.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(set(self.flat.residents.values_list("pk", flat=True)), {self.resident.pk, self.other_resident.pk})

    def test_resident_can_view_assigned_flat_but_not_other_flat(self):
        self.flat.residents.add(self.resident)
        other_flat = Flat.objects.create(society=self.society, block="C", flat_number="301")

        self.client.force_login(self.resident)
        response = self.client.get(reverse("society:flat_detail", args=[self.flat.pk]))
        self.assertEqual(response.status_code, 200)

        response = self.client.get(reverse("society:flat_detail", args=[other_flat.pk]))
        self.assertEqual(response.status_code, 302)

    def test_resident_cannot_edit_flat(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("society:flat_edit", args=[self.flat.pk]))
        self.assertEqual(response.status_code, 302)

    def test_flat_validation_rejects_invalid_pincode_not_relevant(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("society:flat_create", args=[self.society.pk]), {
            "society": self.society.pk,
            "block": "",
            "flat_number": "",
            "floor": -1,
            "area_sqft": 0,
        })
        self.assertEqual(response.status_code, 200)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("society:list"))
        self.assertEqual(response.status_code, 302)
