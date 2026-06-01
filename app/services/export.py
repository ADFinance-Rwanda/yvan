# Service helpers for exporting rejected validation rows.

import csv
from io import StringIO
from typing import Iterable

from app.models import ValidationError


def export_rejected_rows(rejected_errors: Iterable[ValidationError]) -> str:
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["row_number", "field_name", "error_code", "error_message", "raw_value"])
    for error in rejected_errors:
        writer.writerow([
            error.row_number,
            error.field_name,
            error.error_code,
            error.error_message,
            error.raw_value or "",
        ])
    return output.getvalue()
