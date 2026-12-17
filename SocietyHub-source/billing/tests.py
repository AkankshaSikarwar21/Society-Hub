from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from society.models import Society, Flat

from .models import MaintenanceBill, PaymentTransaction


class BillingWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("bill-admin", password="Pass1234!", role=User.Role.ADMIN)
        self.resident = User.objects.create_user("bill-resident", password="Pass1234!", role=User.Role.RESIDENT)
        self.other_resident = User.objects.create_user("bill-other", password="Pass1234!", role=User.Role.RESIDENT)

        self.society = Society.objects.create(
            name="Billing Society",
            address="10 Billing Road",
            city="Test City",
            state="Test State",
            pincode="123456",
            administrator=self.admin,
        )
        self.flat = Flat.objects.create(society=self.society, block="B", flat_number="202")
        self.flat.residents.add(self.resident)
        self.other_flat = Flat.objects.create(society=self.society, block="B", flat_number="203")
        self.other_flat.residents.add(self.other_resident)

        self.bill = MaintenanceBill.objects.create(
            flat=self.flat,
            bill_number="TEST-BILL-001",
            billing_month=date.today().replace(day=1),
            maintenance_amount="1500.00",
            additional_charges="250.00",
            due_date=date.today() + timedelta(days=10),
            status=MaintenanceBill.Status.PENDING,
            description="Monthly maintenance",
        )

    def test_resident_can_list_and_view_own_bill(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("billing:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "TEST-BILL-001")

        response = self.client.get(reverse("billing:detail", args=[self.bill.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "1750.00")

    def test_resident_cannot_view_another_residents_bill(self):
        other_bill = MaintenanceBill.objects.create(
            flat=self.other_flat,
            bill_number="TEST-BILL-002",
            billing_month=date.today().replace(day=1),
            maintenance_amount="1000.00",
            additional_charges="0.00",
            due_date=date.today() + timedelta(days=10),
        )
        self.client.force_login(self.resident)
        response = self.client.get(reverse("billing:detail", args=[other_bill.pk]))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_create_bill(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("billing:create"), {
            "flat": self.other_flat.pk,
            "bill_number": "TEST-BILL-003",
            "billing_month": date.today().replace(day=1).isoformat(),
            "maintenance_amount": "2000.00",
            "additional_charges": "100.00",
            "due_date": (date.today() + timedelta(days=15)).isoformat(),
            "status": MaintenanceBill.Status.PENDING,
            "description": "Annual maintenance contribution",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MaintenanceBill.objects.filter(bill_number="TEST-BILL-003").exists())

    def test_admin_can_complete_payment_and_generate_receipt(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("billing:payment_create", args=[self.bill.pk]), {
            "payer": self.resident.pk,
            "amount": "1750.00",
            "payment_date": timezone.now().strftime("%Y-%m-%dT%H:%M"),
            "payment_method": PaymentTransaction.PaymentMethod.BANK_TRANSFER,
            "transaction_reference": "TEST-TXN-001",
        })
        self.assertEqual(response.status_code, 302)
        payment = PaymentTransaction.objects.get(bill=self.bill)
        self.assertEqual(payment.status, PaymentTransaction.Status.PENDING)

        response = self.client.post(reverse("billing:payment_manage", args=[payment.pk]), {"action": "complete"})
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.bill.refresh_from_db()
        self.assertEqual(payment.status, PaymentTransaction.Status.COMPLETED)
        self.assertTrue(payment.receipt_number)
        self.assertEqual(self.bill.status, MaintenanceBill.Status.PAID)

    def test_resident_cannot_manage_bill(self):
        self.client.force_login(self.resident)
        response = self.client.post(reverse("billing:manage", args=[self.bill.pk]), {
            "status": MaintenanceBill.Status.PAID,
        })
        self.assertEqual(response.status_code, 302)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, MaintenanceBill.Status.PENDING)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("billing:list"))
        self.assertEqual(response.status_code, 302)

    def test_invalid_bill_date_and_amount_are_rejected(self):
        self.client.force_login(self.admin)
        second_day = date.today().replace(day=2)
        response = self.client.post(reverse("billing:create"), {
            "flat": self.flat.pk,
            "bill_number": "INVALID-BILL",
            "billing_month": second_day.isoformat(),
            "maintenance_amount": "-10.00",
            "additional_charges": "0.00",
            "due_date": second_day.isoformat(),
            "status": MaintenanceBill.Status.PENDING,
            "description": "Invalid form test",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MaintenanceBill.objects.filter(bill_number="INVALID-BILL").exists())

    def test_resident_can_create_payment_for_own_bill(self):
        self.client.force_login(self.resident)
        response = self.client.post(reverse("billing:payment_create", args=[self.bill.pk]), {
            "amount": "1750.00",
            "payment_date": timezone.now().strftime("%Y-%m-%dT%H:%M"),
            "payment_method": PaymentTransaction.PaymentMethod.UPI,
            "transaction_reference": "UPI-TEST-001",
        })
        self.assertEqual(response.status_code, 302)
        payment = PaymentTransaction.objects.get(bill=self.bill)
        self.assertEqual(payment.payer, self.resident)
        self.assertEqual(payment.status, PaymentTransaction.Status.PENDING)

    def test_duplicate_payment_record_is_prevented(self):
        PaymentTransaction.objects.create(
            bill=self.bill,
            payer=self.resident,
            amount="1750.00",
            payment_date=timezone.now(),
            payment_method=PaymentTransaction.PaymentMethod.CASH,
            status=PaymentTransaction.Status.PENDING,
            recorded_by=self.resident,
        )
        self.client.force_login(self.resident)
        response = self.client.get(reverse("billing:payment_create", args=[self.bill.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(PaymentTransaction.objects.filter(bill=self.bill).count(), 1)

    def test_resident_cannot_view_other_residents_payment(self):
        payment = PaymentTransaction.objects.create(
            bill=self.bill,
            payer=self.resident,
            amount="1750.00",
            payment_date=timezone.now(),
            payment_method=PaymentTransaction.PaymentMethod.CASH,
            status=PaymentTransaction.Status.COMPLETED,
            receipt_number="RCPT-TEST-OTHER",
            recorded_by=self.admin,
        )
        self.client.force_login(self.other_resident)
        response = self.client.get(reverse("billing:payment_detail", args=[payment.pk]))
        self.assertEqual(response.status_code, 302)

    def test_admin_cannot_complete_payment_with_wrong_amount(self):
        payment = PaymentTransaction.objects.create(
            bill=self.bill,
            payer=self.resident,
            amount="100.00",
            payment_date=timezone.now(),
            payment_method=PaymentTransaction.PaymentMethod.CASH,
            status=PaymentTransaction.Status.PENDING,
            recorded_by=self.resident,
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("billing:payment_manage", args=[payment.pk]), {"action": "complete"})
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.bill.refresh_from_db()
        self.assertEqual(payment.status, PaymentTransaction.Status.PENDING)
        self.assertEqual(self.bill.status, MaintenanceBill.Status.PENDING)

    def test_receipt_is_not_available_before_completion(self):
        payment = PaymentTransaction.objects.create(
            bill=self.bill,
            payer=self.resident,
            amount="1750.00",
            payment_date=timezone.now(),
            payment_method=PaymentTransaction.PaymentMethod.CASH,
            status=PaymentTransaction.Status.PENDING,
            recorded_by=self.resident,
        )
        self.client.force_login(self.resident)
        response = self.client.get(reverse("billing:payment_receipt", args=[payment.pk]))
        self.assertEqual(response.status_code, 404)
