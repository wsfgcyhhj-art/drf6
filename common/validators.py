from datetime import date

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied


def validate_product_age(token):
    try:
        birthdate = date.fromisoformat(token.get("birthdate"))
    except (TypeError, ValueError):
        raise PermissionDenied(
            "Укажите дату рождения, чтобы создать продукт."
        ) from None

    today = timezone.localdate()
    birthday_ahead = (today.month, today.day) < (birthdate.month, birthdate.day)
    age = today.year - birthdate.year - birthday_ahead
    if age < settings.PRODUCT_MIN_AGE:
        raise PermissionDenied(
            f"Вам должно быть {settings.PRODUCT_MIN_AGE} лет, чтобы создать продукт."
        )
