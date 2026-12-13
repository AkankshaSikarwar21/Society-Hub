
from django.contrib import admin
from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "resident",
        "flat",
        "category",
        "priority",
        "status",
        "assigned_to",
        "created_at",
    )

    list_filter = (
        "category",
        "priority",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "description",
        "resident__username",
        "flat__flat_number",
    )

    list_editable = ("priority", "status", "assigned_to")

    readonly_fields = ("created_at", "updated_at")

    ordering = ("-created_at",)
