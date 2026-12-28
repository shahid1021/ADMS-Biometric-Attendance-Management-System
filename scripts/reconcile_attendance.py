"""Remove only duplicate historical rows created by an earlier field mapping."""

import argparse
import csv
from datetime import datetime
from pathlib import Path

from sqlalchemy import delete, select

from app.database.connection import SessionLocal
from app.models.attendance import AttendanceRecord
from app.models.device import Device


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile historical rows against a verified CSV."
    )
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--serial-number", required=True)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        device = db.scalar(
            select(Device).where(Device.serial_number == args.serial_number)
        )
        if device is None:
            print(f"Device not found: {args.serial_number}")
            return 1

        expected: dict[tuple[str, datetime], tuple[int, int]] = {}
        with args.csv_file.open(newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                if not row["user_pin"].strip():
                    continue
                timestamp = datetime.strptime(
                    row["timestamp"],
                    "%Y-%m-%d %H:%M:%S",
                )
                expected[(row["user_pin"].strip(), timestamp)] = (
                    int(row["status"]),
                    int(row["verify_type"]),
                )

        rows = list(
            db.scalars(
                select(AttendanceRecord).where(
                    AttendanceRecord.device_id == device.id,
                    AttendanceRecord.work_code.is_(None),
                )
            )
        )
        remove_ids = [
            row.id
            for row in rows
            if (
                expected.get((row.user_pin, row.punch_time)) is not None
                and expected[(row.user_pin, row.punch_time)]
                != (row.status, row.verify_type)
            )
        ]
        result = db.execute(
            delete(AttendanceRecord).where(AttendanceRecord.id.in_(remove_ids))
        )
        db.commit()
        print(f"Removed duplicate rows: {result.rowcount}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
