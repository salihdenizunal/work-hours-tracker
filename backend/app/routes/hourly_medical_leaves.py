from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import AnnualLeave, HourlyMedicalLeave, MedicalReport, PersonalLeave, User
from ..schemas import HourlyMedicalLeaveCreate, HourlyMedicalLeaveOut, HourlyMedicalLeaveUpdate

router = APIRouter(prefix="/hourly-medical-leaves", tags=["hourly-medical-leaves"])


def _overlap_exists(
    db: Session,
    user_id: int,
    day: date,
    start_time,
    end_time,
    exclude_id: int | None = None,
) -> bool:
    query = db.query(HourlyMedicalLeave).filter(
        HourlyMedicalLeave.user_id == user_id,
        HourlyMedicalLeave.day == day,
        HourlyMedicalLeave.start_time < end_time,
        HourlyMedicalLeave.end_time > start_time,
    )
    if exclude_id is not None:
        query = query.filter(HourlyMedicalLeave.id != exclude_id)

    return query.first() is not None


@router.post("", response_model=HourlyMedicalLeaveOut, status_code=status.HTTP_201_CREATED)
def create_hourly_medical_leave(
    payload: HourlyMedicalLeaveCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HourlyMedicalLeaveOut:
    if payload.day.weekday() == 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Records cannot be added on Sundays")

    annual_leave = (
        db.query(AnnualLeave)
        .filter(AnnualLeave.user_id == current_user.id, AnnualLeave.day == payload.day)
        .first()
    )
    if annual_leave:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Annual leave already exists for this day")

    medical_report = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id, MedicalReport.day == payload.day)
        .first()
    )
    if medical_report:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Medical report already exists for this day")

    # Check for time overlap with personal leave records
    personal_leave_overlap = (
        db.query(PersonalLeave)
        .filter(
            PersonalLeave.user_id == current_user.id,
            PersonalLeave.day == payload.day,
            PersonalLeave.start_time < payload.end_time,
            PersonalLeave.end_time > payload.start_time,
        )
        .first()
    )
    if personal_leave_overlap:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hourly medical leave overlaps with personal leave")

    if _overlap_exists(db, current_user.id, payload.day, payload.start_time, payload.end_time):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hourly medical leave overlaps an existing interval")

    leave = HourlyMedicalLeave(
        user_id=current_user.id,
        day=payload.day,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return leave


@router.delete("/{leave_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_hourly_medical_leave(
    leave_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    leave = (
        db.query(HourlyMedicalLeave)
        .filter(HourlyMedicalLeave.id == leave_id, HourlyMedicalLeave.user_id == current_user.id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hourly medical leave not found")

    db.delete(leave)
    db.commit()


@router.put("/{leave_id}", response_model=HourlyMedicalLeaveOut)
def update_hourly_medical_leave(
    leave_id: int,
    payload: HourlyMedicalLeaveUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HourlyMedicalLeaveOut:
    leave = (
        db.query(HourlyMedicalLeave)
        .filter(HourlyMedicalLeave.id == leave_id, HourlyMedicalLeave.user_id == current_user.id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hourly medical leave not found")

    if leave.day.weekday() == 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Records cannot be added on Sundays")

    if _overlap_exists(
        db,
        current_user.id,
        leave.day,
        payload.start_time,
        payload.end_time,
        exclude_id=leave.id,
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hourly medical leave overlaps an existing interval")

    leave.start_time = payload.start_time
    leave.end_time = payload.end_time
    db.commit()
    db.refresh(leave)
    return leave


@router.get("", response_model=list[HourlyMedicalLeaveOut])
def list_hourly_medical_leaves(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[HourlyMedicalLeaveOut]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    return (
        db.query(HourlyMedicalLeave)
        .filter(HourlyMedicalLeave.user_id == current_user.id, HourlyMedicalLeave.day >= start, HourlyMedicalLeave.day < end)
        .order_by(HourlyMedicalLeave.day.asc(), HourlyMedicalLeave.start_time.asc())
        .all()
    )
