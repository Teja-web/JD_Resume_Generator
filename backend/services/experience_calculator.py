from datetime import date
import re

from schemas import WorkExperience


MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


def _month_index(value: str | None, default_month: int) -> int | None:
    if not value:
        return None

    normalized = value.strip().lower()
    if normalized in {"present", "current", "now"}:
        today = date.today()
        return today.year * 12 + today.month - 1

    year_match = re.search(r"\b(19|20)\d{2}\b", normalized)
    if not year_match:
        return None

    year = int(year_match.group(0))
    month = default_month
    for name, number in MONTHS.items():
        if re.search(rf"\b{name}\b", normalized):
            month = number
            break

    numeric_month = re.search(r"\b(1[0-2]|0?[1-9])\b", normalized)
    if numeric_month and "-" in normalized:
        month = int(numeric_month.group(1))

    return year * 12 + month - 1


def calculate_years_of_experience(experiences: list[WorkExperience]) -> int:
    intervals: list[tuple[int, int]] = []

    for experience in experiences:
        start = _month_index(experience.start_date, 1)
        end = _month_index(experience.end_date, 12)
        if start is None or end is None or end < start:
            continue
        intervals.append((start, end + 1))

    if not intervals:
        return 0

    intervals.sort()
    merged: list[list[int]] = []
    for start, end in intervals:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)

    total_months = sum(end - start for start, end in merged)
    return total_months // 12
