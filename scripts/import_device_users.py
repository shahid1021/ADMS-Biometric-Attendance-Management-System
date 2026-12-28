"""Import device user names into the employee master table."""

import argparse
import csv
from pathlib import Path

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.employee import Employee


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Import device users into employees without deleting data."
    )
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--device-serial", required=True)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        inserted = 0
        updated = 0
        with args.csv_file.open(newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                user_pin = row["user_pin"].strip()
                full_name = row["full_name"].strip()
                if not user_pin or not full_name:
                    continue
                employee = db.scalar(
                    select(Employee).where(Employee.user_pin == user_pin)
                )
                if employee is None:
                    employee = Employee(user_pin=user_pin, full_name=full_name)
                    db.add(employee)
                    inserted += 1
                else:
                    employee.full_name = full_name
                    updated += 1
        db.commit()
        print(f"Inserted: {inserted}")
        print(f"Updated: {updated}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
