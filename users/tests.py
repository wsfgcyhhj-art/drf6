from secrets import token_urlsafe

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from .models import User


class UserTests(TestCase):
    def test_superuser_needs_phone(self):
        with self.assertRaisesMessage(ValueError, "телефон"):
            User.objects.create_superuser("admin@example.com")
        with self.assertRaises(ValidationError):
            User.objects.create_superuser(
                "admin@example.com", phone_number="998700123456"
            )
        self.assertFalse(User.objects.exists())

    def test_promoting_user_requires_phone(self):
        user = User.objects.create_user("user@example.com")
        user.is_superuser = True
        with self.assertRaises(ValidationError) as error:
            user.full_clean()
        self.assertIn("phone_number", error.exception.message_dict)
        with self.assertRaises(IntegrityError), transaction.atomic():
            user.save()

    def test_createsuperuser_and_admin_forms(self):
        call_command(
            "createsuperuser",
            email="admin@example.com",
            phone_number="+996700123456",
            interactive=False,
            verbosity=0,
        )
        admin = User.objects.get()
        self.assertTrue(admin.is_superuser and admin.is_staff)
        self.assertEqual(admin.phone_number, "996700123456")
        self.client.force_login(admin)
        for url in (
            reverse("admin:users_user_add"),
            reverse("admin:users_user_change", args=[admin.pk]),
        ):
            response = self.client.get(url)
            self.assertContains(response, 'name="email"')
            self.assertContains(response, 'name="phone_number"')


class AuthTests(APITestCase):
    def setUp(self):
        self.data = {"email": "Student@Example.com", "password": token_urlsafe(15)}

    def register(self, **kwargs):
        return self.client.post(
            reverse("register"), {**self.data, **kwargs}, format="json"
        )

    def test_register_without_phone_and_login(self):
        response = self.register(is_staff=True, is_superuser=True)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get()
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(user.phone_number, "")
        self.assertEqual(user.email, "student@example.com")
        self.assertTrue(user.check_password(self.data["password"]))
        login = self.client.post(reverse("login"), self.data, format="json")
        self.assertEqual(login.status_code, 200)
        access = AccessToken(login.data["access"])
        self.assertEqual(str(access["user_id"]), str(user.pk))
        self.assertIsNone(access["birthdate"])

    def test_invalid_phones(self):
        for phone in ("+998700123456", "99670012345", "9967001234567", "99670012345a"):
            with self.subTest(phone=phone):
                response = self.register(phone_number=phone)
                self.assertEqual(response.status_code, 400)
                self.assertIn("phone_number", response.data)
        self.assertFalse(User.objects.exists())

    def test_valid_phone_and_duplicate_email(self):
        response = self.register(phone_number="996700123456")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["phone_number"], "996700123456")
        self.assertEqual(self.register(email="STUDENT@example.com").status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_invalid_credentials(self):
        self.assertEqual(self.register(email="bad").status_code, 400)
        self.assertEqual(self.register(password="123").status_code, 400)
        self.register()
        wrong = {**self.data, "password": token_urlsafe()}
        self.assertEqual(self.client.post(reverse("login"), wrong).status_code, 400)
        User.objects.update(is_active=False)
        self.assertEqual(self.client.post(reverse("login"), self.data).status_code, 400)

    def test_swagger_forms(self):
        self.assertEqual(self.client.get(reverse("swagger")).status_code, 200)
        schema = self.client.get(
            reverse("schema"), HTTP_ACCEPT="application/json"
        ).json()
        for name in ("register", "login"):
            operation = schema["paths"][reverse(name)]["post"]
            body = operation["requestBody"]["content"]["application/json"]
            ref = body["schema"]["$ref"].split("/")[-1]
            fields = schema["components"]["schemas"][ref]
            self.assertCountEqual(fields["required"], ["email", "password"])
            self.assertNotIn("username", fields["properties"])
            self.assertEqual("phone_number" in fields["properties"], name == "register")
