"""
Role-Based Access Control (RBAC) permissions for MediSwitch.
Roles defined in docs/Projec.docx: user, pharmacy, admin.
"""
from rest_framework.permissions import BasePermission


class IsAuthenticatedUser(BasePermission):
    message = "Authentication is required to access this resource."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and getattr(request.user, "is_authenticated", False))


class IsAdminRole(BasePermission):
    message = "Admin role is required to perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and request.user.role == "admin"
        )


class IsPharmacyRole(BasePermission):
    message = "Pharmacy role is required to perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and request.user.role == "pharmacy"
        )


class IsUserRole(BasePermission):
    message = "Patient/User role is required to perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and request.user.role == "user"
        )


class IsAdminOrPharmacy(BasePermission):
    message = "Pharmacy or Admin role is required to perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and getattr(request.user, "is_authenticated", False)
            and request.user.role in ("pharmacy", "admin")
        )
