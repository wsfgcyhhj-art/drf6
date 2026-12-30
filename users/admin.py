from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import BaseUserCreationForm, UserChangeForm

from .models import User


class CreateUserForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "phone_number", "birthdate")


class EditUserForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = CreateUserForm
    form = EditUserForm
    ordering = ("email",)
    list_display = ("email", "phone_number", "is_active", "is_staff", "is_superuser")
    search_fields = ("email", "phone_number")
    readonly_fields = ("registration_source", "last_login")
    fieldsets = (
        (None, {"fields": ("email", "phone_number", "birthdate", "password")}),
        (
            "Профиль",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "registration_source",
                    "last_login",
                )
            },
        ),
        (
            "Права",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "fields": (
                    "email",
                    "phone_number",
                    "birthdate",
                    "password1",
                    "password2",
                )
            },
        ),
    )
