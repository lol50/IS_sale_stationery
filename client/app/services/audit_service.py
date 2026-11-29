from app.models.audit_log import AuditLog



def log_action(session, user_login, action, details):
    session.add(
        AuditLog(
            user_login=user_login,
            action=action,
            details=details
        )
    )