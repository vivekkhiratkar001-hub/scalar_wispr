from datetime import datetime
from sqlalchemy import String, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base

class Sample(Base):
    __tablename__ = "samples"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token: Mapped[str] = mapped_column(String(4), unique=True)
    test_type: Mapped[str] = mapped_column(String(80))
    collected_date: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30))
    expected_ready_date: Mapped[str] = mapped_column(String(20))
    counter_hours: Mapped[str] = mapped_column(String(30), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class CallLog(Base):
    __tablename__ = "call_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    language: Mapped[str] = mapped_column(String(5))
    token: Mapped[str] = mapped_column(String(4), nullable=True)
    input_method: Mapped[str] = mapped_column(String(30))
    outcome: Mapped[str] = mapped_column(String(60))
