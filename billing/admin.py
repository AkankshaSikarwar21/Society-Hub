
from django.contrib import admin
from .models import MaintenanceBill, PaymentTransaction


@admin.register(MaintenanceBill)
class MaintenanceBillAdmin(admin.ModelAdmin):
    list_display = (
        "bill_number",
        "flat",
        "billing_month",
        "maintenance_amount",
        "additional_charges",
        "status",
        "due_date",
    )

    list_filter = ("status", "billing_month", "due_date")
    search_fields = ("bill_number", "flat__flat_number", "flat__block")
    ordering = ("-billing_month",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "bill",
        "payer",
        "amount",
        "payment_date",
        "payment_method",
        "status",
        "receipt_number",
        "recorded_by",
    )
    list_filter = ("status", "payment_method", "payment_date")
    search_fields = (
        "bill__bill_number",
        "payer__username",
        "transaction_reference",
        "receipt_number",
    )
    readonly_fields = ("receipt_number", "created_at", "updated_at")
