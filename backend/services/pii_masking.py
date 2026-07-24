import re

from schemas import PersonalDetails


def _mask_value(text: str, value: str | None, token: str) -> str:
    if not value:
        return text
    return re.sub(re.escape(value), token, text, flags=re.IGNORECASE)


def mask_pii(text: str, details: PersonalDetails) -> str:
    text = _mask_value(text, details.name, "[NAME]")
    text = _mask_value(text, details.email, "[EMAIL]")
    return _mask_value(text, details.phone, "[PHONE]")
