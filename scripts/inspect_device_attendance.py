"""Inspect raw attendance payloads without changing device records."""

import argparse
from pathlib import Path

from zk import ZK, const


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect the raw attendance response from a ZKTeco-compatible device."
    )
    parser.add_argument("--host", default="192.168.1.31")
    parser.add_argument("--port", type=int, default=4371)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--output", type=Path, default=Path("device_attendance_raw.bin"))
    args = parser.parse_args()

    client = ZK(args.host, port=args.port, timeout=args.timeout, ommit_ping=True)
    connection = None
    try:
        print(f"Connecting to {args.host}:{args.port}...")
        connection = client.connect()
        connection.read_sizes()
        payload, size = connection.read_with_buffer(const.CMD_ATTLOG_RRQ)
        args.output.write_bytes(payload)

        payload_size = len(payload)
        declared_size = int.from_bytes(payload[:4], "little") if payload_size >= 4 else 0
        record_count = connection.records
        print(f"Device record count: {record_count}")
        print(f"Payload bytes: {payload_size}")
        print(f"Reported data bytes: {declared_size}")
        print(f"Received bytes: {size}")
        if record_count:
            print(f"Bytes per record estimate: {declared_size / record_count:.2f}")
        print(f"Raw payload written to {args.output.resolve()}")
        print(f"First bytes: {payload[:64].hex(' ')}")
        return 0
    except Exception as exc:
        print(f"Raw device read failed: {exc}")
        return 1
    finally:
        if connection is not None:
            connection.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
