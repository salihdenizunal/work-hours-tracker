from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import AnnualLeave, MedicalReport, Record, RecordType, User
from ..schemas import RecordCreate, RecordOut, RecordUpdate

router = APIRouter(prefix="/records", tags=["records"])


def _day_window(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    return start, end


def _medical_leave_exists(db: Session, user_id: int, day: date) -> bool:
    return (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == user_id, MedicalReport.day == day)
        .first()
        is not None
    )


def _annual_leave_exists(db: Session, user_id: int, day: date) -> bool:
    return (
        db.query(AnnualLeave)
        .filter(AnnualLeave.user_id == user_id, AnnualLeave.day == day)
        .first()
        is not None
    )


def _blocked_leave_exists(db: Session, user_id: int, day: date) -> bool:
    return _medical_leave_exists(db, user_id, day) or _annual_leave_exists(db, user_id, day)


@router.post("", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def add_record(
    payload: RecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecordOut:
    record_day = payload.datetime.date()
    if record_day.weekday() == 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Records cannot be added on Sundays")

    if _blocked_leave_exists(db, current_user.id, record_day):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot add records on a leave day")

    try:
        record_type = RecordType(payload.type)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid record type") from exc

    record = Record(user_id=current_user.id, datetime=payload.datetime, type=record_type)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("", response_model=list[RecordOut])
def get_records_by_date(
    date: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RecordOut]:
    start, end = _day_window(date)
    records = (
        db.query(Record)
        .filter(Record.user_id == current_user.id, Record.datetime >= start, Record.datetime < end)
        .order_by(Record.datetime.asc())
        .all()
    )
    return records


@router.get("/month", response_model=list[RecordOut])
def get_records_by_month(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RecordOut]:
    year, month_number = map(int, month.split("-"))
    start = datetime(year, month_number, 1)
    if month_number == 12:
        end = datetime(year + 1, 1, 1)
    else:
        end = datetime(year, month_number + 1, 1)

    records = (
        db.query(Record)
        .filter(Record.user_id == current_user.id, Record.datetime >= start, Record.datetime < end)
        .order_by(Record.datetime.asc())
        .all()
    )
    return records


@router.put("/{record_id}", response_model=RecordOut)
def update_record(
    record_id: int,
    payload: RecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecordOut:
    record = db.query(Record).filter(Record.id == record_id, Record.user_id == current_user.id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    try:
        record_type = RecordType(payload.type)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid record type") from exc

    if payload.datetime.date().weekday() == 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Records cannot be added on Sundays")

    if _blocked_leave_exists(db, current_user.id, payload.datetime.date()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot modify records on a leave day")

    record.datetime = payload.datetime
    record.type = record_type
    db.commit()
    db.refresh(record)
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    record = db.query(Record).filter(Record.id == record_id, Record.user_id == current_user.id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    db.delete(record)
    db.commit()
