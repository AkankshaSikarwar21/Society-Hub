from django.contrib import admin

from .models import Notice


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "society",
        "priority",
        "is_published",
        "published_at",
        "expires_at",
        "created_by",
    )
    list_filter = ("society", "priority", "is_published", "created_at")
    search_fields = ("title", "content", "society__name")
    ordering = ("-created_at",)
    readonly_fields = ("published_at", "created_at", "updated_at")
