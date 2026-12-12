"""DRF Serializers for MediSwitch Core Auth, Users, and Audit Logs."""
import re
from rest_framework import serializers
from .models import AuditLog, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["user_id", "name", "email", "mobile", "role", "is_active", "created_at"]
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, trim_whitespace=True)
    email = serializers.EmailField(max_length=191, required=False, allow_blank=True, allow_null=True)
    mobile = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    password = serializers.CharField(min_length=8, max_length=128, write_only=True)
    role = serializers.ChoiceField(
        choices=[("user", "User"), ("pharmacy", "Pharmacy")],
        default="user",
    )

    def validate_email(self, value):
        if not value:
            return None
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_mobile(self, value):
        if not value:
            return None
        cleaned = re.sub(r"[\s\-+]", "", value.strip())
        if not cleaned.isdigit() or len(cleaned) < 10 or len(cleaned) > 15:
            raise serializers.ValidationError("Enter a valid 10 to 15 digit mobile number.")
        if User.objects.filter(mobile=cleaned).exists():
            raise serializers.ValidationError("An account with this mobile number already exists.")
        return cleaned

    def validate(self, attrs):
        if not attrs.get("email") and not attrs.get("mobile"):
            raise serializers.ValidationError(
                "Please provide at least an email address or a mobile number."
            )
        return attrs

    def create(self, validated_data):
        raw_password = validated_data.pop("password")
        user = User(
            name=validated_data["name"],
            email=validated_data.get("email"),
            mobile=validated_data.get("mobile"),
            role=validated_data.get("role", User.ROLE_USER),
            is_active=True,
        )
        user.set_password(raw_password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(required=False, allow_blank=True)
    email = serializers.CharField(required=False, allow_blank=True)
    mobile = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = (
            attrs.get("identifier")
            or attrs.get("email")
            or attrs.get("mobile")
            or ""
        ).strip()
        if not identifier:
            raise serializers.ValidationError("Please enter your email or mobile number.")
        attrs["identifier"] = identifier
        return attrs


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.name", read_only=True, default=None)
    user_role = serializers.CharField(source="user.role", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            "log_id",
            "user_id",
            "user_name",
            "user_role",
            "action",
            "record_type",
            "record_id",
            "details",
            "timestamp",
        ]
