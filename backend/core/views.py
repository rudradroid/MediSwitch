"""Core REST API Views: Health Check, Auth (Register/Login/Refresh/Me), Admin Audit & Users."""
from django.db import connection
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .audit import log_audit
from .auth import create_access_token, create_refresh_token, decode_token
from .models import AuditLog, Pharmacy, User
from .permissions import IsAdminRole, IsAuthenticatedUser
from .serializers import (
    AuditLogSerializer,
    LoginSerializer,
    RefreshTokenSerializer,
    RegisterSerializer,
    UserSerializer,
)

SAFETY_DISCLAIMER = (
    "MediSwitch is an educational information and coordination prototype. "
    "It does not diagnose diseases, prescribe medicines, authorize substitution, "
    "independently validate prescriptions, or replace a qualified doctor, pharmacist, "
    "or emergency service (Dial 112 in India)."
)


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]

        return Response(
            {
                "status": "ok",
                "service": "MediSwitch Django REST API",
                "database": "connected",
                "table_count": len(tables),
                "tables": sorted(tables),
                "disclaimer": SAFETY_DISCLAIMER,
            },
            status=status.HTTP_200_OK,
        )


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        log_audit(
            user=user,
            action="USER_REGISTER",
            record_type="Users",
            record_id=user.user_id,
            details=f"Registered account with role='{user.role}'.",
        )

        return Response(
            {
                "message": "Registration successful.",
                "user": UserSerializer(user).data,
                "tokens": {
                    "access": create_access_token(user),
                    "refresh": create_refresh_token(user),
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["identifier"]
        raw_password = serializer.validated_data["password"]

        user = (
            User.objects.filter(Q(email__iexact=identifier) | Q(mobile=identifier))
            .first()
        )
        if not user or not user.check_password(raw_password):
            log_audit(
                user=user if user else None,
                action="USER_LOGIN_FAILED",
                record_type="Users",
                record_id=user.user_id if user else None,
                details=f"Failed login attempt for identifier='{identifier}'.",
            )
            return Response(
                {"detail": "Invalid email/mobile or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"detail": "This account is deactivated. Please contact an administrator."},
                status=status.HTTP_403_FORBIDDEN,
            )

        log_audit(
            user=user,
            action="USER_LOGIN",
            record_type="Users",
            record_id=user.user_id,
            details=f"Successful login as role='{user.role}'.",
        )

        return Response(
            {
                "message": "Login successful.",
                "user": UserSerializer(user).data,
                "tokens": {
                    "access": create_access_token(user),
                    "refresh": create_refresh_token(user),
                },
            },
            status=status.HTTP_200_OK,
        )


class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = decode_token(serializer.validated_data["refresh"], expected_type="refresh")
        try:
            user = User.objects.get(user_id=int(payload["sub"]), is_active=True)
        except (User.DoesNotExist, ValueError, TypeError):
            return Response(
                {"detail": "User account not found or inactive."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {"access": create_access_token(user)},
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticatedUser]

    def get(self, request):
        data = UserSerializer(request.user).data
        if request.user.role == User.ROLE_PHARMACY:
            owned = Pharmacy.objects.filter(owner_user=request.user).values(
                "pharmacy_id", "name", "area_locality", "verification_status"
            )
            data["pharmacies"] = list(owned)
        return Response({"user": data}, status=status.HTTP_200_OK)


class AuditLogListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = AuditLog.objects.select_related("user").all()
        action = request.query_params.get("action")
        record_type = request.query_params.get("record_type")
        if action:
            qs = qs.filter(action__icontains=action)
        if record_type:
            qs = qs.filter(record_type__iexact=record_type)

        logs = qs[:100]
        return Response(
            {
                "count": qs.count(),
                "results": AuditLogSerializer(logs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminUserListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        users = User.objects.all().order_by("user_id")
        return Response(
            {
                "count": users.count(),
                "results": UserSerializer(users, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
