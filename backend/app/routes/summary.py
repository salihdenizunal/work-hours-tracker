from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import AnnualLeave
from ..models import HourlyMedicalLeave, MedicalReport, PersonalLeave, Record, User
from ..schemas import DailySummaryOut, ExitSuggestionOut, MonthlySummaryOut
from ..services.calculator import daily_summary, monthly_summary, suggest_exit

router = APIRouter(tags=["summary"])


def _parse_clock_time(clock_time: str | None) -> time:
    if not clock_time:
        return datetime.now().time().replace(microsecond=0)
    try:
        return time.fromisoformat(clock_time)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid clock_time format") from exc


def _records_for_day(db: Session, user_id: int, day: date) -> list[Record]:
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    return (
        db.query(Record)
        .filter(Record.user_id == user_id, Record.datetime >= start, Record.datetime < end)
        .order_by(Record.datetime.asc())
        .all()
    )


def _records_for_month(db: Session, user_id: int, month: str) -> list[Record]:
    year, month_number = map(int, month.split("-"))
    start = datetime(year, month_number, 1)
    if month_number == 12:
        end = datetime(year + 1, 1, 1)
    else:
        end = datetime(year, month_number + 1, 1)

    return (
        db.query(Record)
        .filter(Record.user_id == user_id, Record.datetime >= start, Record.datetime < end)
        .order_by(Record.datetime.asc())
        .all()
    )


def _medical_days_for_month(db: Session, user_id: int, month: str) -> set[date]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    reports = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == user_id, MedicalReport.day >= start, MedicalReport.day < end)
        .all()
    )
    return {report.day for report in reports}


def _annual_days_for_month(db: Session, user_id: int, month: str) -> set[date]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    reports = (
        db.query(AnnualLeave)
        .filter(AnnualLeave.user_id == user_id, AnnualLeave.day >= start, AnnualLeave.day < end)
        .all()
    )
    return {report.day for report in reports}


def _exempt_days_for_month(db: Session, user_id: int, month: str) -> set[date]:
    return _medical_days_for_month(db, user_id, month) | _annual_days_for_month(db, user_id, month)


def _personal_leave_intervals_for_month(
    db: Session,
    user_id: int,
    month: str,
) -> dict[date, list[tuple[datetime, datetime]]]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    leaves = (
        db.query(PersonalLeave)
        .filter(PersonalLeave.user_id == user_id, PersonalLeave.day >= start, PersonalLeave.day < end)
        .all()
    )

    intervals_by_day: dict[date, list[tuple[datetime, datetime]]] = {}
    for leave in leaves:
        interval = (
            datetime.combine(leave.day, leave.start_time),
            datetime.combine(leave.day, leave.end_time),
        )
        intervals_by_day.setdefault(leave.day, []).append(interval)

    return intervals_by_day


def _hourly_medical_leave_intervals_for_month(
    db: Session,
    user_id: int,
    month: str,
) -> dict[date, list[tuple[datetime, datetime]]]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    leaves = (
        db.query(HourlyMedicalLeave)
        .filter(HourlyMedicalLeave.user_id == user_id, HourlyMedicalLeave.day >= start, HourlyMedicalLeave.day < end)
        .all()
    )

    intervals_by_day: dict[date, list[tuple[datetime, datetime]]] = {}
    for leave in leaves:
        interval = (
            datetime.combine(leave.day, leave.start_time),
            datetime.combine(leave.day, leave.end_time),
        )
        intervals_by_day.setdefault(leave.day, []).append(interval)

    return intervals_by_day


def _personal_leave_hours_for_year(db: Session, user_id: int, year: int) -> float:
    start = date(year, 1, 1)
    end = date(year + 1, 1, 1)
    leaves = (
        db.query(PersonalLeave)
        .filter(PersonalLeave.user_id == user_id, PersonalLeave.day >= start, PersonalLeave.day < end)
        .all()
    )

    total_hours = 0.0
    for leave in leaves:
        total_hours += (datetime.combine(leave.day, leave.end_time) - datetime.combine(leave.day, leave.start_time)).total_seconds() / 3600
    return total_hours


@router.get("/summary/daily", response_model=DailySummaryOut)
def get_daily_summary(
    date: date = Query(...),
    clock_time: str | None = Query(None, pattern=r"^\d{2}:\d{2}(:\d{2})?$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DailySummaryOut:
    records = _records_for_day(db, current_user.id, date)
    medical_days = _exempt_days_for_month(db, current_user.id, date.strftime("%Y-%m"))
    personal_leave_intervals = _personal_leave_intervals_for_month(db, current_user.id, date.strftime("%Y-%m"))
    hourly_medical_leave_intervals = _hourly_medical_leave_intervals_for_month(db, current_user.id, date.strftime("%Y-%m"))
    open_until = datetime.combine(date, _parse_clock_time(clock_time))
    summary = daily_summary(
        records,
        date,
        exempt_days=medical_days,
        open_until=open_until,
        leave_intervals=personal_leave_intervals.get(date, []),
        medical_leave_intervals=hourly_medical_leave_intervals.get(date, []),
    )
    return DailySummaryOut(date=date, **summary)


@router.get("/summary/monthly", response_model=MonthlySummaryOut)
def get_monthly_summary(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    through_date: date | None = Query(None),
    clock_time: str | None = Query(None, pattern=r"^\d{2}:\d{2}(:\d{2})?$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MonthlySummaryOut:
    if through_date and through_date.strftime("%Y-%m") != month:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="through_date must belong to the requested month",
        )

    records = _records_for_month(db, current_user.id, month)
    medical_days = _exempt_days_for_month(db, current_user.id, month)
    personal_leave_intervals = _personal_leave_intervals_for_month(db, current_user.id, month)
    hourly_medical_leave_intervals = _hourly_medical_leave_intervals_for_month(db, current_user.id, month)
    open_until = datetime.combine(through_date, _parse_clock_time(clock_time)) if through_date else None
    summary = monthly_summary(
        records,
        month,
        exempt_days=medical_days,
        through_day=through_date,
        open_until=open_until,
        leave_intervals_by_day=personal_leave_intervals,
        medical_leave_intervals_by_day=hourly_medical_leave_intervals,
    )
    year = int(month.split("-")[0])
    used_personal_leave_hours = _personal_leave_hours_for_year(db, current_user.id, year)
    remaining_personal_leave_hours = max(27.0 - used_personal_leave_hours, 0.0)
    return MonthlySummaryOut(month=month, personal_leave_remaining_hours=round(remaining_personal_leave_hours, 2), **summary)


@router.get("/suggest-exit", response_model=ExitSuggestionOut)
def get_exit_suggestion(
    date: date = Query(...),
    clock_time: str | None = Query(None, pattern=r"^\d{2}:\d{2}(:\d{2})?$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExitSuggestionOut:
    month = date.strftime("%Y-%m")
    records = _records_for_month(db, current_user.id, month)
    medical_days = _exempt_days_for_month(db, current_user.id, month)
    personal_leave_intervals = _personal_leave_intervals_for_month(db, current_user.id, month)
    hourly_medical_leave_intervals = _hourly_medical_leave_intervals_for_month(db, current_user.id, month)
    now_for_selected_day = datetime.combine(date, _parse_clock_time(clock_time))
    suggestion = suggest_exit(
        records,
        date,
        exempt_days=medical_days,
        now=now_for_selected_day,
        leave_intervals_by_day=personal_leave_intervals,
        medical_leave_intervals_by_day=hourly_medical_leave_intervals,
    )
    return ExitSuggestionOut(date=date, **suggestion)
