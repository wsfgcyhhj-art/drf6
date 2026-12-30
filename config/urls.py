from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from products.views import ProductViewSet
from users.google import google_callback, google_login
from users.views import LoginView, RegistrationView

router = SimpleRouter()
router.register("products", ProductViewSet, basename="product")

urlpatterns = [
    path("api/v1/", include(router.urls)),
    path("admin/", admin.site.urls),
    path("api/v1/users/register/", RegistrationView.as_view(), name="register"),
    path("api/v1/users/login/", LoginView.as_view(), name="login"),
    path("api/v1/users/google/", google_login, name="google-login"),
    path("api/v1/users/google/callback/", google_callback, name="google-callback"),
    path("api/v1/users/refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
]
