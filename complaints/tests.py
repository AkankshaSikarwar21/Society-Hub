from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from society.models import Society, Flat

from .models import Complaint


class ComplaintWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin", password="Pass1234!", role=User.Role.ADMIN)
        self.resident = User.objects.create_user("resident", password="Pass1234!", role=User.Role.RESIDENT)
        self.other_resident = User.objects.create_user("other", password="Pass1234!", role=User.Role.RESIDENT)
        self.maintenance = User.objects.create_user("maintenance", password="Pass1234!", role=User.Role.MAINTENANCE)

        self.society = Society.objects.create(
            name="Test Society",
            address="1 Test Road",
            city="Test City",
            state="Test State",
            pincode="123456",
            administrator=self.admin,
        )
        self.flat = Flat.objects.create(society=self.society, block="A", flat_number="101")
        self.flat.residents.add(self.resident)
        self.other_flat = Flat.objects.create(society=self.society, block="A", flat_number="102")
        self.other_flat.residents.add(self.other_resident)

        self.complaint = Complaint.objects.create(
            resident=self.resident,
            flat=self.flat,
            title="Water leakage",
            description="Water is leaking near the kitchen sink.",
            category=Complaint.Category.PLUMBING,
            priority=Complaint.Priority.HIGH,
        )

    def test_resident_can_list_and_create_complaint(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("complaints:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Water leakage")

        response = self.client.post(reverse("complaints:create"), {
            "flat": self.flat.pk,
            "title": "Lift repair",
            "description": "The lift stops between two floors.",
            "category": Complaint.Category.LIFT,
            "priority": Complaint.Priority.URGENT,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Complaint.objects.filter(title="Lift repair", resident=self.resident).exists())

    def test_resident_cannot_view_another_residents_complaint(self):
        other_complaint = Complaint.objects.create(
            resident=self.other_resident,
            flat=self.other_flat,
            title="Cleaning issue",
            description="The corridor is not being cleaned.",
        )
        self.client.force_login(self.resident)
        response = self.client.get(reverse("complaints:detail", args=[other_complaint.pk]))
        self.assertEqual(response.status_code, 302)

    def test_create_rejects_flat_not_owned_by_resident(self):
        self.client.force_login(self.resident)
        response = self.client.post(reverse("complaints:create"), {
            "flat": self.other_flat.pk,
            "title": "Unauthorized complaint",
            "description": "This should not belong to my flat.",
            "category": Complaint.Category.OTHER,
            "priority": Complaint.Priority.MEDIUM,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Complaint.objects.filter(title="Unauthorized complaint").exists())

    def test_admin_can_assign_and_manage_complaint(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("complaints:manage", args=[self.complaint.pk]), {
            "priority": Complaint.Priority.URGENT,
            "status": Complaint.Status.ASSIGNED,
            "assigned_to": self.maintenance.pk,
            "admin_remarks": "Maintenance team assigned.",
        })
        self.assertEqual(response.status_code, 302)
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.status, Complaint.Status.ASSIGNED)
        self.assertEqual(self.complaint.assigned_to, self.maintenance)

    def test_maintenance_can_resolve_assigned_complaint(self):
        self.complaint.assigned_to = self.maintenance
        self.complaint.status = Complaint.Status.ASSIGNED
        self.complaint.save()

        self.client.force_login(self.maintenance)
        response = self.client.post(reverse("complaints:manage", args=[self.complaint.pk]), {
            "status": Complaint.Status.RESOLVED,
            "admin_remarks": "Leak repaired and area checked.",
        })
        self.assertEqual(response.status_code, 302)
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.status, Complaint.Status.RESOLVED)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("complaints:list"))
        self.assertEqual(response.status_code, 302)
