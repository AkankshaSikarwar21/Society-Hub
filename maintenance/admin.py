
from django.contrib import admin
from .models import MaintenanceTicket


@admin.register(MaintenanceTicket)
class MaintenanceTicketAdmin(admin.ModelAdmin):

    list_display = (
        "source_id",
        "category",
        "sub_category",
        "location",
        "urgency",
        "vendor_type",
        "entry_required",
        "created_at",
    )

    list_filter = (
        "category",
        "urgency",
        "vendor_type",
        "entry_required",
    )

    search_fields = (
        "source_id",
        "ticket_text",
        "category",
        "sub_category",
        "location",
    )

    readonly_fields = ("source_id", "created_at")

    ordering = ("-created_at",)

    list_per_page = 25
