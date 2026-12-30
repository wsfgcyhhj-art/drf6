from django.contrib.auth.models import update_last_login
from drf_spectacular.utils import extend_schema
from rest_framework.generics import CreateAPIView, GenericAPIView
from rest_framework.response import Response

from .serializers import LoginSerializer, RegistrationSerializer, TokenSerializer
from .tokens import issue_tokens


@extend_schema(
    summary="Регистрация по email",
    description="Телефон можно не указывать. Пример номера: 996700123456.",
)
class RegistrationView(CreateAPIView):
    authentication_classes = ()
    serializer_class = RegistrationSerializer


class LoginView(GenericAPIView):
    authentication_classes = ()
    serializer_class = LoginSerializer

    @extend_schema(summary="Вход по email", responses=TokenSerializer)
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        update_last_login(None, user)
        return Response(issue_tokens(user))
