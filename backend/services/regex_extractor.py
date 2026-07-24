import re

from schemas import PersonalDetails


EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)
PHONE_PATTERN = re.compile(r"(?:\+91[-\s]?)?[6-9]\d{9}")
NAME_PATTERN = re.compile(
    r"(?im)^(?:name\s*[:\-]\s*)?([A-Za-z][A-Za-z .'-]{1,79})\s*$"
)


def extract_email(text: str) -> str | None:
    match = EMAIL_PATTERN.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    match = PHONE_PATTERN.search(text)
    return match.group(0) if match else None


def extract_name(text: str) -> str | None:
    for match in NAME_PATTERN.finditer(text):
        value = match.group(1).strip()
        if not EMAIL_PATTERN.fullmatch(value) and not PHONE_PATTERN.fullmatch(value):
            return value
    return None


def extract_personal_details(text: str) -> PersonalDetails:
    return PersonalDetails(
        name=extract_name(text),
        email=extract_email(text),
        phone=extract_phone(text),
    )
