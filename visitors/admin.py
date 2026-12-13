
from django.contrib import admin
from .models import Visitor


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):

    list_display = (
        "visitor_name",
        "phone",
        "flat",
        "purpose",
        "status",
        "approved_by",
        "entry_time",
        "exit_time",
    )

    list_filter = ("status", "created_at")

    search_fields = (
        "visitor_name",
        "phone",
        "flat__flat_number",
    )

    list_editable = ("status",)

    readonly_fields = ("created_at",)

    ordering = ("-created_at",)
