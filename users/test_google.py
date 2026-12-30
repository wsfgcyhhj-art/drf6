import json
from io import BytesIO
from secrets import token_urlsafe
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken

from .models import User


@override_settings(GOOGLE_CLIENT_ID="test", GOOGLE_CLIENT_SECRET=token_urlsafe())
class GoogleTests(TestCase):
    def setUp(self):
        self.profile = {
            "sub": "123456",
            "email": "Student@example.com",
            "email_verified": True,
            "given_name": "Алия",
            "family_name": "Абдыева",
        }

    def start(self):
        response = self.client.get(reverse("google-login"))
        self.assertEqual(response.status_code, 302)
        url = urlsplit(response.url)
        self.assertEqual(url.hostname, "accounts.google.com")
        params = parse_qs(url.query)
        self.assertEqual(params["redirect_uri"], [settings.GOOGLE_REDIRECT_URI])
        self.assertNotIn("client_secret", params)
        return params["state"][0]

    def callback(self, state):
        return self.client.get(
            reverse("google-callback"), {"state": state, "code": "test"}
        )

    def login(self):
        with patch(
            "users.google.urlopen",
            side_effect=[
                BytesIO(json.dumps({"access_token": token_urlsafe()}).encode()),
                BytesIO(json.dumps(self.profile).encode()),
            ],
        ):
            return self.callback(self.start())

    def test_first_and_repeat_login(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        user = User.objects.get()
        self.assertEqual(
            str(AccessToken(response.json()["access"])["user_id"]), str(user.pk)
        )
        self.assertEqual(user.email, "student@example.com")
        self.assertEqual(user.registration_source, "google")
        self.assertTrue(user.is_active)
        self.assertFalse(user.has_usable_password())
        self.assertEqual((user.first_name, user.last_name), ("Алия", "Абдыева"))
        self.assertIsNotNone(user.last_login)
        self.profile["given_name"] = "Алина"
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(User.objects.get().first_name, "Алина")

    def test_unverified_email_and_collision_with_local_user(self):
        self.profile["email_verified"] = False
        self.assertEqual(self.login().status_code, 403)
        self.assertFalse(User.objects.exists())
        User.objects.create_user(self.profile["email"])
        self.profile["email_verified"] = True
        self.assertEqual(self.login().status_code, 409)
        self.assertEqual(User.objects.get().registration_source, "local")

    def test_blocked_user_stays_blocked(self):
        self.login()
        User.objects.update(is_active=False)
        self.assertEqual(self.login().status_code, 403)
        self.assertFalse(User.objects.get().is_active)

    def test_state_mismatch_and_replay(self):
        state = self.start()
        self.assertEqual(self.callback("wrong").status_code, 400)
        self.assertEqual(self.callback(state).status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_provider_timeout(self):
        with patch("users.google.urlopen", side_effect=TimeoutError):
            self.assertEqual(self.callback(self.start()).status_code, 502)
        self.assertFalse(User.objects.exists())

    @override_settings(GOOGLE_CLIENT_SECRET="")
    def test_missing_settings(self):
        self.assertEqual(self.client.get(reverse("google-login")).status_code, 503)
