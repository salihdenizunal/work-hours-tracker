import enum
from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class RecordType(str, enum.Enum):
    ENTRY = "entry"
    EXIT = "exit"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    records: Mapped[list["Record"]] = relationship("Record", back_populates="user", cascade="all, delete-orphan")
    medical_reports: Mapped[list["MedicalReport"]] = relationship(
        "MedicalReport",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    annual_leaves: Mapped[list["AnnualLeave"]] = relationship(
        "AnnualLeave",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    personal_leaves: Mapped[list["PersonalLeave"]] = relationship(
        "PersonalLeave",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    hourly_medical_leaves: Mapped[list["HourlyMedicalLeave"]] = relationship(
        "HourlyMedicalLeave",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Record(Base):
    __tablename__ = "records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    datetime: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, index=True)
    type: Mapped[RecordType] = mapped_column(Enum(RecordType), nullable=False)

    user: Mapped[User] = relationship("User", back_populates="records")


class MedicalReport(Base):
    __tablename__ = "medical_reports"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_medical_reports_user_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow)

    user: Mapped[User] = relationship("User", back_populates="medical_reports")


class AnnualLeave(Base):
    __tablename__ = "annual_leaves"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_annual_leaves_user_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow)

    user: Mapped[User] = relationship("User", back_populates="annual_leaves")


class PersonalLeave(Base):
    __tablename__ = "personal_leaves"
    __table_args__ = (
        UniqueConstraint("user_id", "day", "start_time", "end_time", name="uq_personal_leaves_user_day_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow)

    user: Mapped[User] = relationship("User", back_populates="personal_leaves")


class HourlyMedicalLeave(Base):
    __tablename__ = "hourly_medical_leaves"
    __table_args__ = (
        UniqueConstraint("user_id", "day", "start_time", "end_time", name="uq_hourly_medical_leaves_user_day_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False, default=datetime.utcnow)

    user: Mapped[User] = relationship("User", back_populates="hourly_medical_leaves")
