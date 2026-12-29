"""Read one Linux interface as a Zabbix agent master item."""
import argparse
import json
from pathlib import Path
import re
import time


def snapshot(name, mbps, root=Path("/sys/class/net")):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}", name) or mbps <= 0:
        raise ValueError("Invalid interface or capacity")
    base = root / name
    row = {"time": int(time.time()), "interface": name,
           "ifindex": int((base / "ifindex").read_text()),
           "capacity": mbps * 1000000,
           "up": int((base / "operstate").read_text().strip() == "up")}
    for field in ("rx_bytes", "tx_bytes", "rx_errors", "tx_errors"):
        row[field] = int((base / "statistics" / field).read_text())
    return row


def rates(before, after):
    elapsed = after["time"] - before["time"]
    if elapsed <= 0 or any(before[k] != after[k] for k in ("interface", "ifindex", "capacity")):
        return None
    output = {}
    for field in ("rx_bytes", "tx_bytes", "rx_errors", "tx_errors"):
        delta = after[field] - before[field]
        if delta < 0:
            return None
        output[field] = delta / elapsed
    output["util_pct"] = 800 * max(output["rx_bytes"], output["tx_bytes"]) / after["capacity"]
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("interface")
    parser.add_argument("mbps", type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(snapshot(args.interface, args.mbps)))
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot sample local interface: {exc}")
