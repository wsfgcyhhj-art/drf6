from datetime import date
from secrets import token_urlsafe
from unittest.mock import patch

from django.urls import reverse
from rest_framework.test import APITestCase

from users.models import User
from users.tokens import issue_tokens

from .models import Product


class ProductTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "owner@example.com", birthdate=date(1998, 3, 1)
        )
        cls.staff = User.objects.create_user("staff@example.com", is_staff=True)
        cls.other = User.objects.create_user("other@example.com")
        cls.data = {"name": "Чай", "price": "100.00"}
        product = Product.objects.create(owner=cls.owner, **cls.data)
        cls.detail = reverse("product-detail", args=[product.pk])
        cls.list_url = reverse("product-list")

    def test_moderator_can_manage_products_but_not_create(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(self.list_url, self.data).status_code, 403)
        self.assertEqual(len(self.client.get(self.list_url).data), 1)
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        self.assertEqual(self.client.put(self.detail, self.data).status_code, 200)
        response = self.client.patch(
            self.detail, {"name": "Кофе", "owner": self.staff.pk}
        )
        self.assertEqual(response.status_code, 200)
        product = Product.objects.get()
        self.assertEqual(product.name, "Кофе")
        self.assertEqual(product.owner, self.owner)
        self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertFalse(Product.objects.exists())

    def test_other_user_cannot_access_product(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.list_url).data, [])
        self.assertEqual(self.client.get(self.detail).status_code, 403)
        self.assertEqual(self.client.patch(self.detail, self.data).status_code, 403)
        self.assertEqual(self.client.delete(self.detail).status_code, 403)

    def test_owner_creates_and_edits_product(self):
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer " + issue_tokens(self.owner)["access"]
        )
        response = self.client.post(
            self.list_url, {**self.data, "owner": self.other.pk}
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["owner"], self.owner.pk)
        self.assertEqual(self.client.patch(self.detail, self.data).status_code, 200)

    def test_anonymous_access_denied(self):
        self.assertEqual(self.client.get(self.list_url).status_code, 401)
        self.assertEqual(self.client.post(self.list_url, self.data).status_code, 401)


class AgeTests(APITestCase):
    def post_product(self, token):
        return self.client.post(
            reverse("product-list"),
            {"name": "Хлеб", "price": 40, "birthdate": "1980-01-01"},
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    def test_birthdate_from_registration_survives_refresh(self):
        credentials = {"email": "new@example.com", "password": token_urlsafe(18)}
        registration = self.client.post(
            reverse("register"), {**credentials, "birthdate": "2008-12-30"}
        )
        self.assertEqual(registration.status_code, 201)
        login = self.client.post(reverse("login"), credentials)
        self.assertEqual(login.status_code, 200)
        User.objects.update(birthdate=None)
        with patch(
            "common.validators.timezone.localdate", return_value=date(2026, 12, 29)
        ):
            response = self.post_product(login.data["access"])
            self.assertEqual(response.status_code, 403)
            self.assertEqual(
                response.data["detail"],
                "Вам должно быть 18 лет, чтобы создать продукт.",
            )
        self.assertFalse(Product.objects.exists())
        refresh = self.client.post(
            reverse("refresh"), {"refresh": login.data["refresh"]}
        )
        with patch(
            "common.validators.timezone.localdate", return_value=date(2026, 12, 30)
        ):
            self.assertEqual(self.post_product(refresh.data["access"]).status_code, 201)

    def test_no_date_in_token(self):
        user = User.objects.create_user("nodate@example.com")
        tokens = issue_tokens(user)
        response = self.post_product(tokens["access"])
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data["detail"], "Укажите дату рождения, чтобы создать продукт."
        )
        self.assertEqual(self.post_product(tokens["refresh"]).status_code, 401)
        self.assertFalse(Product.objects.exists())
