from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import AnnualLeave, HourlyMedicalLeave, MedicalReport, PersonalLeave, Record, User
from ..schemas import (
    AnnualLeaveOut,
    DailySummaryOut,
    DashboardOut,
    ExitSuggestionOut,
    HourlyMedicalLeaveOut,
    MedicalReportOut,
    MonthlySummaryOut,
    PersonalLeaveOut,
    RecordOut,
)
from ..routes.summary import (
    _exempt_days_for_month,
    _hourly_medical_leave_intervals_for_month,
    _parse_clock_time,
    _personal_leave_hours_for_year,
    _personal_leave_intervals_for_month,
    _records_for_day,
    _records_for_month,
)
from ..services.calculator import daily_summary, monthly_summary, suggest_exit

router = APIRouter(tags=["dashboard"])


def _month_bounds(month: str) -> tuple[date, date]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)
    return start, end


def _list_medical_reports(db: Session, user_id: int, month: str) -> list[MedicalReport]:
    start, end = _month_bounds(month)
    return (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == user_id, MedicalReport.day >= start, MedicalReport.day < end)
        .order_by(MedicalReport.day.asc())
        .all()
    )


def _list_annual_leaves(db: Session, user_id: int, month: str) -> list[AnnualLeave]:
    start, end = _month_bounds(month)
    return (
        db.query(AnnualLeave)
        .filter(AnnualLeave.user_id == user_id, AnnualLeave.day >= start, AnnualLeave.day < end)
        .order_by(AnnualLeave.day.asc())
        .all()
    )


def _list_personal_leaves(db: Session, user_id: int, month: str) -> list[PersonalLeave]:
    start, end = _month_bounds(month)
    return (
        db.query(PersonalLeave)
        .filter(PersonalLeave.user_id == user_id, PersonalLeave.day >= start, PersonalLeave.day < end)
        .order_by(PersonalLeave.day.asc(), PersonalLeave.start_time.asc())
        .all()
    )


def _list_hourly_medical_leaves(db: Session, user_id: int, month: str) -> list[HourlyMedicalLeave]:
    start, end = _month_bounds(month)
    return (
        db.query(HourlyMedicalLeave)
        .filter(HourlyMedicalLeave.user_id == user_id, HourlyMedicalLeave.day >= start, HourlyMedicalLeave.day < end)
        .order_by(HourlyMedicalLeave.day.asc(), HourlyMedicalLeave.start_time.asc())
        .all()
    )


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(
    date: date = Query(...),
    clock_time: str | None = Query(None, pattern=r"^\d{2}:\d{2}(:\d{2})?$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardOut:
    month = date.strftime("%Y-%m")
    parsed_clock_time = _parse_clock_time(clock_time)
    open_until = datetime.combine(date, parsed_clock_time)

    records = _records_for_day(db, current_user.id, date)
    month_records = _records_for_month(db, current_user.id, month)
    medical_days = _exempt_days_for_month(db, current_user.id, month)
    personal_leave_intervals = _personal_leave_intervals_for_month(db, current_user.id, month)
    hourly_medical_leave_intervals = _hourly_medical_leave_intervals_for_month(db, current_user.id, month)

    daily = daily_summary(
        records,
        date,
        exempt_days=medical_days,
        open_until=open_until,
        leave_intervals=personal_leave_intervals.get(date, []),
        medical_leave_intervals=hourly_medical_leave_intervals.get(date, []),
    )
    monthly = monthly_summary(
        month_records,
        month,
        exempt_days=medical_days,
        through_day=date,
        open_until=open_until,
        leave_intervals_by_day=personal_leave_intervals,
        medical_leave_intervals_by_day=hourly_medical_leave_intervals,
    )
    year = int(month.split("-")[0])
    used_personal_leave_hours = _personal_leave_hours_for_year(db, current_user.id, year)
    remaining_personal_leave_hours = max(27.0 - used_personal_leave_hours, 0.0)

    suggestion = suggest_exit(
        month_records,
        date,
        exempt_days=medical_days,
        now=open_until,
        leave_intervals_by_day=personal_leave_intervals,
        medical_leave_intervals_by_day=hourly_medical_leave_intervals,
    )

    return DashboardOut(
        records=[RecordOut.model_validate(record) for record in records],
        daily_summary=DailySummaryOut(date=date, **daily),
        monthly_summary=MonthlySummaryOut(
            month=month,
            personal_leave_remaining_hours=round(remaining_personal_leave_hours, 2),
            **monthly,
        ),
        suggestion=ExitSuggestionOut(date=date, **suggestion),
        medical_reports=[MedicalReportOut.model_validate(report) for report in _list_medical_reports(db, current_user.id, month)],
        annual_leaves=[AnnualLeaveOut.model_validate(leave) for leave in _list_annual_leaves(db, current_user.id, month)],
        personal_leaves=[PersonalLeaveOut.model_validate(leave) for leave in _list_personal_leaves(db, current_user.id, month)],
        hourly_medical_leaves=[
            HourlyMedicalLeaveOut.model_validate(leave)
            for leave in _list_hourly_medical_leaves(db, current_user.id, month)
        ],
    )
