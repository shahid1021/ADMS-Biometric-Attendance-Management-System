# ADMS Server

FastAPI ADMS server for receiving attendance data from eSSL/ZKTeco biometric
attendance devices using the common ZKTeco PUSH protocol.

## Architecture

- `app/main.py` - Creates the FastAPI application and initializes development tables.
- `app/database/connection.py` - Loads `DATABASE_URL`, configures the SQLAlchemy
  engine and pool, creates sessions, and provides the database check.
- `app/models/` - Device and attendance SQLAlchemy models.
- `app/schemas/` - API response schemas.
- `app/routers/adms.py` - ADMS PUSH and attendance query endpoints.
- `app/services/adms_service.py` - Device registration and transaction parsing.
- `app/adms/` - Reserved for future protocol-specific extensions.

For local development and hardware testing, SQLAlchemy creates the required
tables on startup. A migration tool should replace this before production.

## Installation

Create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `DATABASE_URL` to the PostgreSQL
connection string for the `adms_db` database. Keep credentials out of source
control.

## Run

```powershell
uvicorn app.main:app --reload
```

The interactive Swagger documentation is available at
http://127.0.0.1:8000/docs.

## Django management service

The Django service uses the same PostgreSQL database and existing tables. Keep
FastAPI on port `8000` as the active ADMS receiver while validating Django on
port `8001`:

```powershell
python django_backend/manage.py check
python django_backend/manage.py migrate
python django_backend/manage.py runserver 127.0.0.1:8001
```

The Django service exposes `/`, `/health/`, `/db-check/`, `/admin/`,
`/api/employees/`, and `/api/attendance/`. Its models are unmanaged so Django
does not recreate the existing attendance or employee tables. Framework
tables are created by `migrate`.

Set `DJANGO_DEFAULT_PERMISSION_CLASS` to an authenticated DRF permission for
production. `AllowAny` should only be used temporarily for local testing.

## Test the initial API

```powershell
curl http://127.0.0.1:8000/
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/db-check
curl http://127.0.0.1:8000/api/devices
curl http://127.0.0.1:8000/api/attendance
```

`/` and `/health` do not require PostgreSQL. `/db-check` returns HTTP 503 with
an explicit error if the database is unavailable or the connection string is
not configured correctly.

## ADMS device configuration

Configure each device to use ADMS mode with the public server URL and port.
The device will check in through `/iclock/cdata` and send attendance through
`POST /iclock/cdata?SN=<serial>&table=ATTLOG`. The server responds with the
protocol acknowledgement `OK`.

The current implementation supports tab-separated ATTLOG rows in the common
format:

```text
PIN<TAB>YYYY-MM-DD HH:MM:SS<TAB>Status<TAB>Verify<TAB>WorkCode
```

Request a bounded historical download after the device is registered:

```powershell
curl.exe -X POST `
  "http://127.0.0.1:8000/api/devices/DEVICE_SERIAL/history" `
  -H "Content-Type: application/json" `
  -d '{\"start\":\"2026-11-03T00:00:00\",\"end\":\"2026-11-03T23:59:59\"}'
```

The command is delivered when the device next calls `/iclock/getrequest`.
Historical records are stored through the same ATTLOG parser and duplicate
protection as real-time records. The attendance API supports optional
inclusive `start`, `end`, and `limit` query parameters:

```text
/api/attendance?start=2026-11-03T00:00:00&end=2026-11-03T23:59:59
```

The device-specific history command is implemented as
`C:DATA QUERY ATTLOG`. Test a small date range on one device first and do not
clear device records until the imported data has been verified.

To register a user from the server, first confirm the device has checked in,
then queue a user-information update:

```powershell
curl.exe -X POST `
  "http://127.0.0.1:8000/api/devices/DEVICE_SERIAL/users" `
  -H "Content-Type: application/json" `
  -d '{"user_pin":"9998","full_name":"Remote Test User"}'
```

The device receives the command on its next `/iclock/getrequest` poll. This
creates or updates the user identity only; fingerprint or face enrollment
still requires the device sensor.

## Read historical records directly from a device

The X2008 test device exposes its direct communication port as `4371`.
The read-only utility [scripts/read_device_attendance.py](scripts/read_device_attendance.py)
reads the device memory and writes a CSV file. It does not delete attendance
records, but the terminal is briefly disabled while the SDK reads its memory.

Install the additional dependency:

```powershell
python -m pip install -r requirements.txt
```

Read all records:

```powershell
python scripts/read_device_attendance.py `
  --host 192.0.2.10 `
  --port 4371
```

Read only November 2, 2026:

```powershell
python scripts/read_device_attendance.py `
  --host 192.0.2.10 `
  --port 4371 `
  --start "2026-11-02 00:00:00" `
  --end "2026-11-02 23:59:59" `
  --csv device_attendance_2026-11-02.csv
```

Run this while testing one device only. Verify the CSV before importing any
records into PostgreSQL.

Import a verified CSV for the registered device:

```powershell
python -m scripts.import_device_attendance `
  .\device_attendance_verified.csv `
  --serial-number DEVICE_SERIAL
```

The importer skips blank rows and records that already match the same device,
PIN, timestamp, status, and verification type.

The direct-device parser maps the device's 49-byte record fields to the API's
`status` and `verify_type` fields. Re-extract the CSV after parser changes
before importing additional history.

If an earlier import used the wrong field mapping, reconcile only rows that
duplicate an existing ADMS row:

```powershell
python -m scripts.reconcile_attendance `
  .\device_attendance_corrected.csv `
  --serial-number DEVICE_SERIAL
```

This uses the verified CSV as the source of truth and removes only conflicting
null-work-code rows for the same device, PIN, and timestamp. ADMS rows with a
work code are preserved.

If the CSV contains invalid dates or user IDs, do not import it. Inspect the
raw device response instead:

```powershell
python scripts\inspect_device_attendance.py `
  --host 192.0.2.10 `
  --port 4371
```

This diagnostic only reads the response and writes `device_attendance_raw.bin`;
it does not clear or modify attendance records.

## Employee details

Employee details are stored in the `employees` table and mapped by device user
PIN. Register an employee with:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/employees `
  -H "Content-Type: application/json" `
  -d '{"user_pin":"3000","full_name":"Example Employee","department":"Operations","designation":"Staff"}'
```

Attendance responses include an `employee` object when a matching PIN exists.
Existing attendance rows are not changed; names are resolved when the API is
read.

To read names already stored on the device:

```powershell
python scripts\read_device_users.py `
  --host 192.0.2.10 `
  --port 4371 `
  --csv device_users.csv
```

Review the CSV, then import it into the employee table:

```powershell
python -m scripts.import_device_users `
  .\device_users.csv `
  --device-serial DEVICE_SERIAL
```

The device serial is recorded for audit purposes; employee identity is mapped
by the device user PIN.

The Django admin employee list includes **Sync users from device**. Configure
the device's direct SDK address in `.env` (`ZK_DEVICE_HOST`, `ZK_DEVICE_PORT`,
and `ZK_DEVICE_TIMEOUT`), open `/admin/`, select Employees, and click the
button. The sync adds new device PINs and updates names while preserving
employee codes, departments, designations, and active status.

Test ingestion without hardware:

```powershell
curl "http://127.0.0.1:8000/iclock/cdata?SN=TEST-001&table=ATTLOG" `
  -Method POST `
  -ContentType "text/plain" `
  -Body "1001`t2026-11-02 09:00:00`t0`t1`t0"
```
