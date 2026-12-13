from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "username",
        "email",
        "role",
        "phone",
        "is_active",
        "is_staff",
    )

    list_filter = ("role", "is_active")

    fieldsets = UserAdmin.fieldsets + (
        ("Society Information", {
            "fields": ("role", "phone", "assigned_societies"),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Society Information", {
            "fields": ("role", "phone", "assigned_societies"),
        }),
    )
