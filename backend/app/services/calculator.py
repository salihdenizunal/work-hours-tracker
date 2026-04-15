from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime

from ..models import Record
from .time_utils import (
    DAY_END,
    expected_hours_for_day as expected_hours_for_day_by_policy,
    effective_interval_seconds,
    max_paid_hours_for_day,
    is_sunday,
    is_weekday,
    paid_end_from_start,
)


def _pair_intervals(records: list[Record], day: date) -> list[tuple[datetime, datetime]]:
    ordered = sorted((r for r in records if r.datetime.date() == day), key=lambda r: r.datetime)
    stack: datetime | None = None
    intervals: list[tuple[datetime, datetime]] = []

    for record in ordered:
        if record.type.value == "entry":
            if stack is None:
                stack = record.datetime
        elif record.type.value == "exit" and stack is not None:
            if record.datetime > stack:
                intervals.append((stack, record.datetime))
            stack = None

    return intervals


def _open_entry(records: list[Record], day: date) -> datetime | None:
    ordered = sorted((r for r in records if r.datetime.date() == day), key=lambda r: r.datetime)
    stack: datetime | None = None
    for record in ordered:
        if record.type.value == "entry":
            if stack is None:
                stack = record.datetime
        elif record.type.value == "exit" and stack is not None:
            stack = None
    return stack


def _merge_intervals(intervals: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    if not intervals:
        return []

    ordered = sorted(intervals, key=lambda interval: interval[0])
    merged: list[tuple[datetime, datetime]] = [ordered[0]]

    for start, end in ordered[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))

    return merged


def worked_seconds_for_day(
    records: list[Record],
    day: date,
    open_until: datetime | None = None,
    leave_intervals: list[tuple[datetime, datetime]] | None = None,
    medical_leave_intervals: list[tuple[datetime, datetime]] | None = None,
) -> float:
    if is_sunday(day):
        return 0.0

    intervals = _pair_intervals(records, day)
    if leave_intervals:
        intervals.extend(leave_intervals)
    if medical_leave_intervals:
        intervals.extend(medical_leave_intervals)

    open_entry = _open_entry(records, day)
    if open_entry and open_until and open_until.date() == day and open_until > open_entry:
        intervals.append((open_entry, open_until))

    intervals = _merge_intervals(intervals)

    deduct_lunch = is_weekday(day)

    total = 0.0
    for start, end in intervals:
        total += effective_interval_seconds(start, end, deduct_lunch=deduct_lunch)

    return min(total, max_paid_hours_for_day(day) * 3600)


def expected_hours_for_day(day: date) -> float:
    return expected_hours_for_day_by_policy(day)


def daily_summary(
    records: list[Record],
    day: date,
    exempt_days: set[date] | None = None,
    open_until: datetime | None = None,
    leave_intervals: list[tuple[datetime, datetime]] | None = None,
    medical_leave_intervals: list[tuple[datetime, datetime]] | None = None,
) -> dict[str, float]:
    exempt_days = exempt_days or set()
    if day in exempt_days:
        return {
            "worked_hours": 0.0,
            "expected_hours": 0.0,
            "balance_hours": 0.0,
        }

    worked_hours = worked_seconds_for_day(records, day, open_until=open_until, leave_intervals=leave_intervals, medical_leave_intervals=medical_leave_intervals) / 3600
    expected_hours = expected_hours_for_day(day)
    return {
        "worked_hours": round(worked_hours, 2),
        "expected_hours": expected_hours,
        "balance_hours": round(worked_hours - expected_hours, 2),
    }


def monthly_summary(
    records: list[Record],
    month: str,
    exempt_days: set[date] | None = None,
    through_day: date | None = None,
    open_until: datetime | None = None,
    leave_intervals_by_day: dict[date, list[tuple[datetime, datetime]]] | None = None,
    medical_leave_intervals_by_day: dict[date, list[tuple[datetime, datetime]]] | None = None,
) -> dict[str, float | int]:
    exempt_days = exempt_days or set()
    year, month_num = map(int, month.split("-"))
    days_in_month = monthrange(year, month_num)[1]

    if through_day and (through_day.year != year or through_day.month != month_num):
        raise ValueError("through_day must be within the requested month")

    last_day = through_day.day if through_day else days_in_month
    leave_intervals_by_day = leave_intervals_by_day or {}
    medical_leave_intervals_by_day = medical_leave_intervals_by_day or {}

    total_worked_hours = 0.0
    expected_hours = 0.0
    working_days = 0

    for day_num in range(1, last_day + 1):
        current_day = date(year, month_num, day_num)
        if current_day in exempt_days:
            continue
        if is_weekday(current_day):
            working_days += 1
        expected_hours += expected_hours_for_day(current_day)
        day_open_until = open_until if open_until and open_until.date() == current_day else None
        day_leave_intervals = leave_intervals_by_day.get(current_day, [])
        day_medical_leave_intervals = medical_leave_intervals_by_day.get(current_day, [])
        total_worked_hours += (
            worked_seconds_for_day(records, current_day, open_until=day_open_until, leave_intervals=day_leave_intervals, medical_leave_intervals=day_medical_leave_intervals) / 3600
        )

    balance_hours = total_worked_hours - expected_hours

    return {
        "working_days": working_days,
        "total_worked_hours": round(total_worked_hours, 2),
        "expected_hours": round(expected_hours, 2),
        "balance_hours": round(balance_hours, 2),
    }


def _max_possible_paid_seconds_today(day: date, worked_seconds_so_far: float) -> float:
    return max((max_paid_hours_for_day(day) * 3600) - worked_seconds_so_far, 0.0)


def suggest_exit(
    records: list[Record],
    day: date,
    exempt_days: set[date] | None = None,
    now: datetime | None = None,
    leave_intervals_by_day: dict[date, list[tuple[datetime, datetime]]] | None = None,
    medical_leave_intervals_by_day: dict[date, list[tuple[datetime, datetime]]] | None = None,
) -> dict[str, datetime | None]:
    exempt_days = exempt_days or set()
    if day in exempt_days:
        return {
            "suggested_exit_today": None,
            "suggested_exit_month": None,
        }

    now = now or datetime.now()
    simulated_now_on_day = datetime.combine(day, now.time())
    leave_intervals_by_day = leave_intervals_by_day or {}
    medical_leave_intervals_by_day = medical_leave_intervals_by_day or {}
    worked_seconds = worked_seconds_for_day(
        records,
        day,
        open_until=simulated_now_on_day,
        leave_intervals=leave_intervals_by_day.get(day, []),
        medical_leave_intervals=medical_leave_intervals_by_day.get(day, []),
    )
    expected_day_seconds = expected_hours_for_day(day) * 3600

    month_key = day.strftime("%Y-%m")
    monthly = monthly_summary(
        records,
        month_key,
        exempt_days=exempt_days,
        through_day=day,
        open_until=simulated_now_on_day,
        leave_intervals_by_day=leave_intervals_by_day,
        medical_leave_intervals_by_day=medical_leave_intervals_by_day,
    )
    deficit_seconds = (monthly["expected_hours"] - monthly["total_worked_hours"]) * 3600

    open_entry = _open_entry(records, day)
    if open_entry:
        current_point = simulated_now_on_day
    elif day == now.date():
        current_point = now
    else:
        current_point = simulated_now_on_day

    deduct_lunch = is_weekday(day)
    max_extra_seconds = _max_possible_paid_seconds_today(day, worked_seconds)

    need_today = max(expected_day_seconds - worked_seconds, 0.0)
    need_month = max(deficit_seconds, 0.0)

    effective_today = min(need_today, max_extra_seconds)
    effective_month = min(need_month, max_extra_seconds)

    suggested_today = None
    suggested_month = None

    if not is_sunday(day):
        if effective_today > 0:
            candidate = paid_end_from_start(current_point, effective_today, deduct_lunch=deduct_lunch)
            daily_limit = datetime.combine(day, DAY_END)
            suggested_today = min(candidate, daily_limit)
        else:
            suggested_today = current_point if current_point <= datetime.combine(day, DAY_END) else datetime.combine(day, DAY_END)

        if effective_month > 0:
            candidate = paid_end_from_start(current_point, effective_month, deduct_lunch=deduct_lunch)
            daily_limit = datetime.combine(day, DAY_END)
            suggested_month = min(candidate, daily_limit)
        else:
            suggested_month = current_point if current_point <= datetime.combine(day, DAY_END) else datetime.combine(day, DAY_END)

    return {
        "suggested_exit_today": suggested_today,
        "suggested_exit_month": suggested_month,
    }
