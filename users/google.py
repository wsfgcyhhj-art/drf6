import json
import secrets
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import User
from .tokens import issue_tokens


@require_GET
@never_cache
def google_login(request):
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return JsonResponse({"detail": "Вход через Google не настроен."}, status=503)

    state = secrets.token_urlsafe(32)
    request.session["google_state"] = state
    params = urlencode(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
        }
    )
    return redirect(f"{settings.GOOGLE_AUTH_URL}?{params}")


def google_profile(code):
    data = urlencode(
        {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }
    ).encode()
    with urlopen(
        settings.GOOGLE_TOKEN_URL, data=data, timeout=settings.GOOGLE_TIMEOUT
    ) as response:
        token = json.load(response)["access_token"]
    request = Request(
        settings.GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {token}"}
    )
    with urlopen(request, timeout=settings.GOOGLE_TIMEOUT) as response:
        return json.load(response)


@require_GET
@never_cache
def google_callback(request):
    state = request.session.pop("google_state", None)
    code = request.GET.get("code")
    if (
        not state
        or request.GET.get("state") != state
        or not code
        or "error" in request.GET
    ):
        return JsonResponse({"detail": "Начните вход через Google заново."}, status=400)
    try:
        profile = google_profile(code)
    except (OSError, ValueError, KeyError, TypeError):
        return JsonResponse(
            {"detail": "Не удалось получить данные Google."}, status=502
        )

    if (
        not isinstance(profile, dict)
        or profile.get("email_verified") is not True
        or not isinstance(profile.get("sub"), str)
        or not profile["sub"]
        or not isinstance(profile.get("email"), str)
        or not profile["email"]
    ):
        return JsonResponse({"detail": "Google не подтвердил профиль."}, status=403)

    email = User.objects.normalize_email(profile["email"])
    try:
        with transaction.atomic():
            user = User.objects.filter(google_id=profile["sub"]).first()
            if user is None:
                if User.objects.filter(email__iexact=email).exists():
                    return JsonResponse(
                        {"detail": "Этот email уже зарегистрирован."}, status=409
                    )
                user = User(
                    email=email,
                    google_id=profile["sub"],
                    registration_source=User.Source.GOOGLE,
                    is_active=True,
                )
                user.set_unusable_password()
            if not user.is_active:
                return JsonResponse({"detail": "Аккаунт отключён."}, status=403)
            user.first_name = profile.get("given_name") or ""
            user.last_name = profile.get("family_name") or ""
            user.last_login = timezone.now()
            user.full_clean()
            user.save()
    except (IntegrityError, ValidationError):
        return JsonResponse({"detail": "Не удалось сохранить профиль."}, status=409)

    return JsonResponse(issue_tokens(user))
