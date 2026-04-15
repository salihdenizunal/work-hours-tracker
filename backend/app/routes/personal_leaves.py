from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import AnnualLeave, MedicalReport, PersonalLeave, User
from ..schemas import PersonalLeaveCreate, PersonalLeaveOut, PersonalLeaveUpdate
from ..services.time_utils import POLICY_CHANGE_DATE

MAX_PERSONAL_LEAVE_HOURS_PER_REQUEST = 4.0
MAX_PERSONAL_LEAVE_HOURS_PER_YEAR = 27.0

router = APIRouter(prefix="/personal-leaves", tags=["personal-leaves"])


def _overlap_exists(
    db: Session,
    user_id: int,
    day: date,
    start_time,
    end_time,
    exclude_id: int | None = None,
) -> bool:
    query = db.query(PersonalLeave).filter(
        PersonalLeave.user_id == user_id,
        PersonalLeave.day == day,
        PersonalLeave.start_time < end_time,
        PersonalLeave.end_time > start_time,
    )
    if exclude_id is not None:
        query = query.filter(PersonalLeave.id != exclude_id)

    return query.first() is not None


def _leave_duration_hours(start_time, end_time) -> float:
    start = datetime.combine(date.min, start_time)
    end = datetime.combine(date.min, end_time)
    return (end - start).total_seconds() / 3600


def _yearly_personal_leave_hours(
    db: Session,
    user_id: int,
    year: int,
    exclude_id: int | None = None,
) -> float:
    start = date(year, 1, 1)
    end = date(year + 1, 1, 1)
    query = db.query(PersonalLeave).filter(
        PersonalLeave.user_id == user_id,
        PersonalLeave.day >= start,
        PersonalLeave.day < end,
    )
    if exclude_id is not None:
        query = query.filter(PersonalLeave.id != exclude_id)

    leaves = query.all()
    total = 0.0
    for leave in leaves:
        total += _leave_duration_hours(leave.start_time, leave.end_time)
    return total


def _validate_policy_change_personal_leave_limits(
    db: Session,
    user_id: int,
    day: date,
    start_time,
    end_time,
    exclude_id: int | None = None,
) -> None:
    if day < POLICY_CHANGE_DATE:
        return

    request_hours = _leave_duration_hours(start_time, end_time)
    if request_hours > MAX_PERSONAL_LEAVE_HOURS_PER_REQUEST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Personal leave cannot exceed half day (4 hours) per request",
        )

    used_hours = _yearly_personal_leave_hours(db, user_id, day.year, exclude_id=exclude_id)
    if used_hours + request_hours > MAX_PERSONAL_LEAVE_HOURS_PER_YEAR:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yearly personal leave limit (27 hours) exceeded",
        )


@router.post("", response_model=PersonalLeaveOut, status_code=status.HTTP_201_CREATED)
def create_personal_leave(
    payload: PersonalLeaveCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PersonalLeaveOut:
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

    if _overlap_exists(db, current_user.id, payload.day, payload.start_time, payload.end_time):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Personal leave overlaps an existing interval")

    _validate_policy_change_personal_leave_limits(
        db,
        current_user.id,
        payload.day,
        payload.start_time,
        payload.end_time,
    )

    leave = PersonalLeave(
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
def delete_personal_leave(
    leave_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    leave = (
        db.query(PersonalLeave)
        .filter(PersonalLeave.id == leave_id, PersonalLeave.user_id == current_user.id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Personal leave not found")

    db.delete(leave)
    db.commit()


@router.put("/{leave_id}", response_model=PersonalLeaveOut)
def update_personal_leave(
    leave_id: int,
    payload: PersonalLeaveUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PersonalLeaveOut:
    leave = (
        db.query(PersonalLeave)
        .filter(PersonalLeave.id == leave_id, PersonalLeave.user_id == current_user.id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Personal leave not found")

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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Personal leave overlaps an existing interval")

    _validate_policy_change_personal_leave_limits(
        db,
        current_user.id,
        leave.day,
        payload.start_time,
        payload.end_time,
        exclude_id=leave.id,
    )

    leave.start_time = payload.start_time
    leave.end_time = payload.end_time
    db.commit()
    db.refresh(leave)
    return leave


@router.get("", response_model=list[PersonalLeaveOut])
def list_personal_leaves(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PersonalLeaveOut]:
    year, month_number = map(int, month.split("-"))
    start = date(year, month_number, 1)
    if month_number == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_number + 1, 1)

    return (
        db.query(PersonalLeave)
        .filter(PersonalLeave.user_id == current_user.id, PersonalLeave.day >= start, PersonalLeave.day < end)
        .order_by(PersonalLeave.day.asc(), PersonalLeave.start_time.asc())
        .all()
    )
