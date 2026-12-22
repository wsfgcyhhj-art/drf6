from drf_spectacular.utils import extend_schema
from rest_framework.authtoken.models import Token
from rest_framework.generics import CreateAPIView, GenericAPIView
from rest_framework.response import Response

from .serializers import LoginSerializer, RegistrationSerializer, TokenSerializer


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
        token, _ = Token.objects.get_or_create(user=serializer.validated_data["user"])
        return Response({"token": token.key})
