from __future__ import annotations

from datetime import date, datetime, time, timedelta

DAY_START = time(hour=7, minute=0)
DAY_END = time(hour=21, minute=0)
LUNCH_START = time(hour=12, minute=0)
LUNCH_END = time(hour=13, minute=0)
MAX_DAILY_HOURS = 11.0
WEEKDAY_REQUIRED_HOURS = 8.5


def clamp_datetime(dt: datetime) -> datetime:
    day_start = datetime.combine(dt.date(), DAY_START)
    day_end = datetime.combine(dt.date(), DAY_END)
    if dt < day_start:
        return day_start
    if dt > day_end:
        return day_end
    return dt


def is_weekday(day: date) -> bool:
    return day.weekday() <= 4


def is_saturday(day: date) -> bool:
    return day.weekday() == 5


def is_sunday(day: date) -> bool:
    return day.weekday() == 6


def overlap_seconds(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> float:
    start = max(start_a, start_b)
    end = min(end_a, end_b)
    if end <= start:
        return 0.0
    return (end - start).total_seconds()


def lunch_overlap_seconds(start: datetime, end: datetime) -> float:
    lunch_start = datetime.combine(start.date(), LUNCH_START)
    lunch_end = datetime.combine(start.date(), LUNCH_END)
    return overlap_seconds(start, end, lunch_start, lunch_end)


def effective_interval_seconds(start: datetime, end: datetime, deduct_lunch: bool) -> float:
    if end <= start:
        return 0.0

    start = clamp_datetime(start)
    end = clamp_datetime(end)
    if end <= start:
        return 0.0

    seconds = (end - start).total_seconds()
    if deduct_lunch:
        seconds -= lunch_overlap_seconds(start, end)
    return max(seconds, 0.0)


def paid_end_from_start(start: datetime, needed_seconds: float, deduct_lunch: bool) -> datetime:
    if needed_seconds <= 0:
        return clamp_datetime(start)

    start = clamp_datetime(start)
    end = start + timedelta(seconds=needed_seconds)

    if deduct_lunch:
        while True:
            effective = effective_interval_seconds(start, end, deduct_lunch=True)
            missing = needed_seconds - effective
            if missing <= 0:
                break
            end += timedelta(seconds=missing)

    return clamp_datetime(end)
