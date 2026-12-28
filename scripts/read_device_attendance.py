"""Read attendance records from a ZKTeco-compatible device over TCP."""

import argparse
import csv
from datetime import datetime
from pathlib import Path
import struct

from zk import ZK, const


DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def decode_device_timestamp(raw: bytes) -> datetime:
    """Decode the device's packed ZKTeco timestamp."""
    value = struct.unpack("<I", raw)[0]
    second = value % 60
    value //= 60
    minute = value % 60
    value //= 60
    hour = value % 24
    value //= 24
    day = value % 31 + 1
    value //= 31
    month = value % 12 + 1
    year = value // 12 + 2000
    return datetime(year, month, day, hour, minute, second)


def read_records(connection: object) -> tuple[list[tuple[str, datetime, int, int]], int]:
    """Read the device's 49-byte attendance records."""
    connection.read_sizes()
    payload, received_size = connection.read_with_buffer(const.CMD_ATTLOG_RRQ)
    if len(payload) < 4:
        return [], 0

    declared_size = int.from_bytes(payload[:4], "little")
    record_count = connection.records
    if record_count <= 0:
        return [], 0
    record_size = declared_size // record_count
    if record_size != 49:
        raise ValueError(
            f"Unsupported device attendance record size: {record_size} bytes."
        )

    records = []
    data = payload[4:]
    for offset in range(0, min(declared_size, len(data)), record_size):
        record = data[offset : offset + record_size]
        if len(record) < record_size:
            break
        user_pin = record[2:26].split(b"\0", 1)[0].decode("utf-8", errors="ignore")
        if not user_pin:
            continue
        timestamp = decode_device_timestamp(record[27:31])
        records.append((user_pin, timestamp, record[31], record[26]))
    return records, received_size


def parse_datetime(value: str) -> datetime:
    """Parse a command-line date-time."""
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Expected '{DATE_FORMAT}', received '{value}'."
        ) from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read attendance records without deleting them."
    )
    parser.add_argument("--host", default="192.168.1.31")
    parser.add_argument("--port", type=int, default=4371)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--start", type=parse_datetime)
    parser.add_argument("--end", type=parse_datetime)
    parser.add_argument("--csv", type=Path, default=Path("device_attendance.csv"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.start and args.end and args.end < args.start:
        print("Error: --end must be later than or equal to --start.", file=sys.stderr)
        return 2

    device = ZK(args.host, port=args.port, timeout=args.timeout, ommit_ping=True)
    connection = None
    print(f"Connecting to {args.host}:{args.port}...")
    try:
        connection = device.connect()
        connection.disable_device()
        records, _ = read_records(connection)
        filtered = [
            record
            for record in records
            if (args.start is None or record[1] >= args.start)
            and (args.end is None or record[1] <= args.end)
        ]
    finally:
        if connection is not None:
            connection.enable_device()
            connection.disconnect()

    with args.csv.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["user_pin", "timestamp", "status", "verify_type", "work_code"])
        for record in filtered:
            writer.writerow(
                [
                    record[0],
                    record[1].strftime(DATE_FORMAT),
                    record[2],
                    record[3],
                    "",
                ]
            )

    print(f"Read {len(filtered)} valid attendance record(s).")
    print(f"CSV written to {args.csv.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
