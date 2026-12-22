from django.contrib import admin
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from users.views import LoginView, RegistrationView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/users/register/", RegistrationView.as_view(), name="register"),
    path("api/v1/users/login/", LoginView.as_view(), name="login"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
]
