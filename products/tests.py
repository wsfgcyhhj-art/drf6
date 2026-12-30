from django.urls import reverse
from rest_framework.test import APITestCase

from users.models import User

from .models import Product


class ProductTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("owner@example.com")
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
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.list_url, {**self.data, "owner": self.other.pk}
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["owner"], self.owner.pk)
        self.assertEqual(self.client.patch(self.detail, self.data).status_code, 200)

    def test_anonymous_access_denied(self):
        self.assertEqual(self.client.get(self.list_url).status_code, 401)
        self.assertEqual(self.client.post(self.list_url, self.data).status_code, 401)
