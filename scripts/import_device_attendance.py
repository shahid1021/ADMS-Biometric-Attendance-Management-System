"""Import verified device attendance CSV records into PostgreSQL."""

import argparse
import csv
from datetime import datetime
import hashlib
from pathlib import Path

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.attendance import AttendanceRecord
from app.models.device import Device

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Import verified attendance records without duplicates."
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

        inserted = 0
        skipped = 0
        with args.csv_file.open(newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                user_pin = row["user_pin"].strip()
                if not user_pin:
                    skipped += 1
                    continue

                punch_time = datetime.strptime(row["timestamp"], DATE_FORMAT)
                status = int(row["status"])
                verify_type = int(row["verify_type"])
                existing = db.scalar(
                    select(AttendanceRecord).where(
                        AttendanceRecord.device_id == device.id,
                        AttendanceRecord.user_pin == user_pin,
                        AttendanceRecord.punch_time == punch_time,
                        AttendanceRecord.status == status,
                        AttendanceRecord.verify_type == verify_type,
                    )
                )
                if existing is not None:
                    skipped += 1
                    continue

                raw_data = "\t".join(
                    [
                        user_pin,
                        punch_time.strftime(DATE_FORMAT),
                        str(status),
                        str(verify_type),
                        row.get("work_code", "").strip(),
                    ]
                )
                source_key = hashlib.sha256(
                    f"{args.serial_number}|{raw_data}".encode("utf-8")
                ).hexdigest()
                db.add(
                    AttendanceRecord(
                        device_id=device.id,
                        user_pin=user_pin,
                        punch_time=punch_time,
                        status=status,
                        verify_type=verify_type,
                        work_code=row.get("work_code", "").strip() or None,
                        source_key=source_key,
                        raw_data=raw_data,
                    )
                )
                inserted += 1

        db.commit()
        print(f"Inserted: {inserted}")
        print(f"Skipped: {skipped}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
