from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+?996[0-9]{9}\Z",
    message="Введите 996 и ещё 9 цифр, например 996700123456.",
)


class UserManager(BaseUserManager):
    @classmethod
    def normalize_email(cls, email):
        return super().normalize_email(email).lower()

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Укажите email.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.full_clean()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("Суперпользователю нужны права is_staff и is_superuser.")
        if not extra_fields.get("phone_number"):
            raise ValueError("Укажите телефон суперпользователя.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Source(models.TextChoices):
        LOCAL = "local", "Локально"
        GOOGLE = "google", "Google"

    first_name = models.CharField("Имя", max_length=150, blank=True)
    last_name = models.CharField("Фамилия", max_length=150, blank=True)
    registration_source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.LOCAL, editable=False
    )
    google_id = models.CharField(max_length=255, unique=True, null=True, editable=False)

    email = models.EmailField(unique=True)
    phone_number = models.CharField(
        "Телефон", max_length=13, blank=True, validators=[phone_validator]
    )
    birthdate = models.DateField("Дата рождения", null=True, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ в админку", default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ("phone_number",)

    class Meta:
        constraints = (
            models.CheckConstraint(
                condition=models.Q(is_superuser=False) | ~models.Q(phone_number=""),
                name="superuser_requires_phone",
            ),
        )

    def clean(self):
        super().clean()
        self.email = User.objects.normalize_email(self.email)
        self.phone_number = (self.phone_number or "").removeprefix("+")
        if self.is_superuser and not self.phone_number:
            raise ValidationError(
                {"phone_number": "Укажите телефон суперпользователя."}
            )

    def __str__(self):
        return self.email
