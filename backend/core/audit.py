"""Centralized Audit_Logs recording utility (Synopsis Sec. 5.5 & 6.1)."""
from typing import Optional
from .models import AuditLog, User


def log_audit(
    user: Optional[User],
    action: str,
    record_type: str,
    record_id: Optional[str] = None,
    details: Optional[str] = None,
) -> AuditLog:
    return AuditLog.objects.create(
        user=user if (user and getattr(user, "is_authenticated", False)) else None,
        action=action[:120],
        record_type=record_type[:80],
        record_id=str(record_id)[:80] if record_id is not None else None,
        details=details,
    )
