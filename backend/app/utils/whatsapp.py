import re
from urllib.parse import quote


def normalize_phone_digits(phone: str | None) -> str | None:
    """Normalize an Indian or international phone string to E.164-like digits for wa.me."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10 and digits[0] in "6789":
        return f"91{digits}"
    if 10 <= len(digits) <= 15:
        return digits
    return None


def build_whatsapp_url(phone: str | None, message: str) -> str | None:
    digits = normalize_phone_digits(phone)
    if not digits:
        return None
    return f"https://wa.me/{digits}?text={quote(message, safe='')}"
