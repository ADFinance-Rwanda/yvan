# Service helpers for normalising numbers and dates.

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Optional


def normalize_number(value: Any) -> Decimal | None:
    if value is None:
        return None

    if isinstance(value, (int, float, Decimal)):
        return Decimal(value)

    text = str(value).strip()
    if text == "":
        return None

    text = re.sub(r"(?i)rwf|rf|rwf\s*", "", text)
    text = text.replace("\u00A0", " ").strip()

    if "." in text and "," not in text:
        parts = text.split(".")
        if len(parts[-1]) == 3:
            text = text.replace(".", "")

    if "," in text and "." not in text:
        parts = text.split(",")
        if len(parts[-1]) == 3:
            text = text.replace(",", "")

    text = text.replace(" ", "")
    cleaned = re.sub(r"[^0-9.-]", "", text)

    if cleaned.count("-") > 1 or cleaned.count(".") > 1:
        raise ValueError("Cannot normalise number")

    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("Cannot normalise number") from exc


def parse_date_value(value: Any) -> date | None:
    if value is None:
        return None

    text = str(value).strip()
    if text == "":
        return None

    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("Invalid date format") from exc


def normalise_amount(value: Any) -> Optional[Decimal]:
    return normalize_number(value)


def normalise_date(value: Any):
    return parse_date_value(value)
