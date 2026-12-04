from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers

from .models import TOTPDevice

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    two_factor = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "is_staff", "two_factor")
        read_only_fields = fields

    def get_two_factor(self, obj):
        return TOTPDevice.objects.filter(user=obj, confirmed=True).exists()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    full_name = serializers.CharField(max_length=120)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    accept_terms = serializers.BooleanField()

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Este e-mail não pode ser usado. Entre na sua conta ou use outro.")
        return value

    def validate_accept_terms(self, value):
        if not value:
            raise serializers.ValidationError("Aceite os termos de uso e a política de privacidade para continuar.")
        return value

    def validate(self, attrs):
        validate_password(attrs["password"], user=User(email=attrs["email"], full_name=attrs["full_name"]))
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"],
            lgpd_consent_at=timezone.now(),
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)
    otp = serializers.CharField(required=False, allow_blank=True, max_length=10)
    device = serializers.CharField(required=False, allow_blank=True, max_length=80)
