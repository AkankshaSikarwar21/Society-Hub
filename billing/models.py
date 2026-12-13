
from django.db import models
from django.conf import settings
from django.utils import timezone


class MaintenanceBill(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        OVERDUE = "OVERDUE", "Overdue"

    flat = models.ForeignKey(
        "society.Flat",
        on_delete=models.CASCADE,
        related_name="bills"
    )

    bill_number = models.CharField(max_length=30, unique=True)

    billing_month = models.DateField(
        help_text="Use the first day of the billing month."
    )

    maintenance_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    additional_charges = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    due_date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING
    )

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total_amount(self):
        return self.maintenance_amount + self.additional_charges

    def save(self, *args, **kwargs):
        if self.due_date < timezone.localdate() and self.status == self.Status.PENDING:
            self.status = self.Status.OVERDUE
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.bill_number} - {self.flat}"


class PaymentTransaction(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        UPI = "UPI", "UPI"
        CHEQUE = "CHEQUE", "Cheque"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    bill = models.OneToOneField(
        MaintenanceBill,
        on_delete=models.PROTECT,
        related_name="payment_transaction",
    )
    payer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payment_transactions",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(default=timezone.now)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.BANK_TRANSFER,
    )
    transaction_reference = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    receipt_number = models.CharField(max_length=40, unique=True, null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_payment_transactions",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-payment_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["transaction_reference"],
                condition=~models.Q(transaction_reference=""),
                name="unique_nonempty_payment_reference",
            )
        ]

    def __str__(self):
        return f"Payment for {self.bill.bill_number} - {self.get_status_display()}"
