from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class UserSignup(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RecordCreate(BaseModel):
    datetime: datetime
    type: Literal["entry", "exit"]


class RecordUpdate(BaseModel):
    datetime: datetime
    type: Literal["entry", "exit"]


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    datetime: datetime
    type: str


class DailySummaryOut(BaseModel):
    date: date
    worked_hours: float
    expected_hours: float
    balance_hours: float


class MonthlySummaryOut(BaseModel):
    month: str
    working_days: int
    total_worked_hours: float
    expected_hours: float
    balance_hours: float
    personal_leave_remaining_hours: float


class ExitSuggestionOut(BaseModel):
    date: date
    suggested_exit_today: datetime | None
    suggested_exit_month: datetime | None


class MedicalReportCreate(BaseModel):
    day: date


class MedicalReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    day: date
    created_at: datetime


class AnnualLeaveCreate(BaseModel):
    day: date


class AnnualLeaveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    day: date
    created_at: datetime


class PersonalLeaveCreate(BaseModel):
    day: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_range(self) -> "PersonalLeaveCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class PersonalLeaveUpdate(BaseModel):
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_range(self) -> "PersonalLeaveUpdate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class PersonalLeaveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    day: date
    start_time: time
    end_time: time
    created_at: datetime


class HourlyMedicalLeaveCreate(BaseModel):
    day: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_range(self) -> "HourlyMedicalLeaveCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class HourlyMedicalLeaveUpdate(BaseModel):
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_range(self) -> "HourlyMedicalLeaveUpdate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class HourlyMedicalLeaveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    day: date
    start_time: time
    end_time: time
    created_at: datetime


class DashboardOut(BaseModel):
    records: list[RecordOut]
    daily_summary: DailySummaryOut
    monthly_summary: MonthlySummaryOut
    suggestion: ExitSuggestionOut
    medical_reports: list[MedicalReportOut]
    annual_leaves: list[AnnualLeaveOut]
    personal_leaves: list[PersonalLeaveOut]
    hourly_medical_leaves: list[HourlyMedicalLeaveOut]
