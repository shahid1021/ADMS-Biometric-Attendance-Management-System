"""Read user names and PINs stored on a ZKTeco-compatible device."""

import argparse
import csv
from pathlib import Path

from zk import ZK


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export device users without changing device data."
    )
    parser.add_argument("--host", default="192.168.1.31")
    parser.add_argument("--port", type=int, default=4371)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--csv", type=Path, default=Path("device_users.csv"))
    args = parser.parse_args()

    client = ZK(args.host, port=args.port, timeout=args.timeout, ommit_ping=True)
    connection = None
    try:
        print(f"Connecting to {args.host}:{args.port}...")
        connection = client.connect()
        users = connection.get_users() or []
    finally:
        if connection is not None:
            connection.disconnect()

    with args.csv.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["user_pin", "full_name", "privilege", "group_id"])
        for user in users:
            writer.writerow(
                [user.user_id, user.name, user.privilege, user.group_id]
            )

    print(f"Read {len(users)} device user(s).")
    print(f"CSV written to {args.csv.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
