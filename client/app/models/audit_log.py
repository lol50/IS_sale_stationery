from sqlalchemy import Column, Integer, String, Text, DateTime, func
from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_log"

    log_id = Column(Integer, primary_key=True)
    user_login = Column(String)
    action = Column(String)
    details = Column(Text)
    event_time = Column(DateTime, server_default=func.now())