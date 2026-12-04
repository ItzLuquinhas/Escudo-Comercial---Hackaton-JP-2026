import pyotp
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
from core.crypto import encrypt
from core.ratelimit import LoginGuard

from .models import ApiToken, TOTPDevice
from .serializers import LoginSerializer, RegisterSerializer, UserSerializer
from .totp import verify_and_consume

LOCKED = {"detail": "Muitas tentativas incorretas. Aguarde 15 minutos e tente de novo.", "code": "locked"}
BAD_LOGIN = {"detail": "E-mail ou senha incorretos."}


def check_credentials(request, data):
    """Valida e-mail, senha e (se ativo) o código do 2FA. Devolve (usuário, resposta_de_erro)."""
    email = data["email"].lower()
    guard = LoginGuard(request, email)
    if guard.locked():
        return None, Response(LOCKED, status=status.HTTP_429_TOO_MANY_REQUESTS)

    user = authenticate(request, username=email, password=data["password"])
    if user is None:
        guard.fail()
        audit(request, "login_failed")
        return None, Response(BAD_LOGIN, status=status.HTTP_400_BAD_REQUEST)

    device = TOTPDevice.objects.filter(user=user, confirmed=True).first()
    if device:
        otp = data.get("otp", "")
        if not otp:
            return None, Response({"detail": "Informe o código do aplicativo autenticador.", "code": "otp_required"},
                                  status=status.HTTP_400_BAD_REQUEST)
        if not verify_and_consume(device, otp):
            guard.fail()
            audit(request, "login_otp_failed")
            return None, Response({"detail": "Código incorreto ou expirado.", "code": "otp_invalid"},
                                  status=status.HTTP_400_BAD_REQUEST)
    guard.reset()
    return user, None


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
        user, error = check_credentials(request, serializer.validated_data)
        if error:
            return error
        login(request, user)  # troca a chave da sessão (evita fixação de sessão)
        audit(request, "login")
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        audit(request, "logout")
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TokenView(APIView):
    """App nativo: troca e-mail/senha por um token (mostrado só uma vez). DELETE revoga o token atual."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "POST" else super().get_permissions()

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, error = check_credentials(request, serializer.validated_data)
        if error:
            return error
        key, _ = ApiToken.issue(user, serializer.validated_data.get("device", ""))
        audit(request, "token_issued", f"user:{user.pk}")
        return Response({"token": key, "user": UserSerializer(user).data}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        if isinstance(request.auth, ApiToken):
            request.auth.delete()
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
        user.delete()  # as fotos e laudos são apagados do disco por sinais (post_delete)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ExportView(APIView):
    """Direito de acesso/portabilidade (LGPD, art. 18): entrega os dados da pessoa em JSON."""

    def get(self, request):
        from billing.models import Subscription
        from business.models import Business
        from business.serializers import BusinessSerializer, ChecklistItemSerializer
        from claims.models import ClaimSubmission
        from evidence.models import Evidence
        from notifications.models import NotificationPrefs
        from organizations.models import Membership

        businesses = Business.objects.filter(owner=request.user).order_by("id")
        data = {
            "user": UserSerializer(request.user).data,
            "consent_at": request.user.lgpd_consent_at,
            "businesses": [
                {**BusinessSerializer(b).data, "checklist": ChecklistItemSerializer(b.checklist.all(), many=True).data}
                for b in businesses
            ],
            "evidence": list(Evidence.objects.filter(business__owner=request.user).values(
                "id", "business_id", "category", "title", "estimated_value", "note", "sha256",
                "latitude", "longitude", "created_at")),
            "claims": list(ClaimSubmission.objects.filter(business__owner=request.user).values(
                "id", "kind", "status", "protocol", "partner__name", "consent_at", "created_at")),
            "subscription": list(Subscription.objects.filter(user=request.user).values(
                "plan", "status", "current_period_end")),
            "notification_prefs": list(NotificationPrefs.objects.filter(user=request.user).values(
                "email_enabled", "push_enabled", "whatsapp_enabled", "whatsapp_number")),
            "organizations": list(Membership.objects.filter(user=request.user).values(
                "organization__name", "role", "share_stats", "joined_at")),
        }
        audit(request, "data_export")
        return Response(data)


# ----- Segundo fator (2FA) -----
class TwoFactorSetupView(APIView):
    def post(self, request):
        device = TOTPDevice.objects.filter(user=request.user).first()
        if device and device.confirmed:
            return Response({"detail": "O 2FA já está ativo."}, status=status.HTTP_400_BAD_REQUEST)
        secret = pyotp.random_base32()
        TOTPDevice.objects.update_or_create(
            user=request.user, defaults={"secret_enc": encrypt(secret), "confirmed": False, "last_step": 0})
        uri = pyotp.TOTP(secret).provisioning_uri(name=request.user.email, issuer_name="Escudo Comercial")
        return Response({"secret": secret, "otpauth_uri": uri})


class TwoFactorConfirmView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        device = TOTPDevice.objects.filter(user=request.user).first()
        if device is None or device.confirmed:
            return Response({"detail": "Inicie a configuração do 2FA primeiro."}, status=status.HTTP_400_BAD_REQUEST)
        if not verify_and_consume(device, request.data.get("code", "")):
            return Response({"detail": "Código incorreto. Confira o horário do celular e tente de novo."},
                            status=status.HTTP_400_BAD_REQUEST)
        device.confirmed = True
        device.save(update_fields=["confirmed"])
        audit(request, "2fa_enabled")
        return Response(UserSerializer(request.user).data)


class TwoFactorDisableView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        device = TOTPDevice.objects.filter(user=request.user, confirmed=True).first()
        if device is None:
            return Response({"detail": "O 2FA não está ativo."}, status=status.HTTP_400_BAD_REQUEST)
        if not request.user.check_password(request.data.get("password", "")) or \
                not verify_and_consume(device, request.data.get("code", "")):
            return Response({"detail": "Senha ou código incorretos."}, status=status.HTTP_400_BAD_REQUEST)
        device.delete()
        audit(request, "2fa_disabled")
        return Response(UserSerializer(request.user).data)
