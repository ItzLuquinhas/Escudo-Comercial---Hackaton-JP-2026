from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from core.audit import audit

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer


class CsrfView(APIView):
    """O front chama isto ao abrir o site para receber o cookie CSRF."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        login(request, user)
        audit(request, "register", f"user:{user.pk}")
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["email"].lower(),
            password=serializer.validated_data["password"],
        )
        if user is None:
            audit(request, "login_failed")
            return Response({"detail": "E-mail ou senha incorretos."}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)  # troca a chave da sessão (evita fixação de sessão)
        audit(request, "login")
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        audit(request, "logout")
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def delete(self, request):
        """Direito de eliminação (LGPD, art. 18): apaga a conta e tudo que depende dela."""
        if not request.user.check_password(request.data.get("password", "")):
            return Response({"detail": "Senha incorreta."}, status=status.HTTP_400_BAD_REQUEST)
        audit(request, "account_deleted", f"user:{request.user.pk}")
        user = request.user
        logout(request)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ExportView(APIView):
    """Direito de acesso/portabilidade (LGPD, art. 18): entrega os dados da pessoa em JSON."""

    def get(self, request):
        from business.models import Business
        from business.serializers import BusinessSerializer, ChecklistItemSerializer

        business = Business.objects.filter(owner=request.user).first()
        audit(request, "data_export")
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "business": BusinessSerializer(business).data if business else None,
                "checklist": ChecklistItemSerializer(business.checklist.all(), many=True).data if business else [],
            }
        )
