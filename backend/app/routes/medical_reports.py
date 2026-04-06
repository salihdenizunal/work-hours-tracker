from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import AnnualLeave, MedicalReport, PersonalLeave, Record, User
from ..schemas import MedicalReportCreate, MedicalReportOut

router = APIRouter(prefix="/medical-reports", tags=["medical-reports"])


def _day_window(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    return start, end


@router.post("", response_model=MedicalReportOut, status_code=status.HTTP_201_CREATED)
def create_medical_report(
    payload: MedicalReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MedicalReportOut:
    if payload.day.weekday() == 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Records cannot be added on Sundays")

    start, end = _day_window(payload.day)

    has_record = (
        db.query(Record)
        .filter(Record.user_id == current_user.id, Record.datetime >= start, Record.datetime < end)
        .first()
        is not None
    )
    if has_record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot add medical report on a day with records")

    annual_leave = (
        db.query(AnnualLeave)
        .filter(AnnualLeave.user_id == current_user.id, AnnualLeave.day == payload.day)
        .first()
    )
    if annual_leave:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Annual leave already exists for this day")

    personal_leave = (
        db.query(PersonalLeave)
        .filter(PersonalLeave.user_id == current_user.id, PersonalLeave.day == payload.day)
        .first()
    )
    if personal_leave:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Personal leave already exists for this day")

    existing = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id, MedicalReport.day == payload.day)
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Medical report already exists for this day")

    report = MedicalReport(user_id=current_user.id, day=payload.day)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_medical_report(
    day: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id, MedicalReport.day == day)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found")

    db.delete(report)
    db.commit()


@router.get("", response_model=list[MedicalReportOut])
def list_medical_reports(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MedicalReportOut]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    return (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id, MedicalReport.day >= start, MedicalReport.day < end)
        .order_by(MedicalReport.day.asc())
        .all()
    )
