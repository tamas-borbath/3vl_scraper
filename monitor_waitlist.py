#!/usr/bin/env python3
import csv
import shutil
from datetime import datetime
from pathlib import Path

from analyze_participants import compute_stats
from scrape_participants import main as scrape_main

CSV_PATH = Path(__file__).with_name("participants.csv")
HISTORY_PATH = Path(__file__).with_name("waitlist_history.csv")
ARCHIVE_DIR = Path(__file__).with_name("history")


def load_last_waitlist():
    if not HISTORY_PATH.exists():
        return None
    with HISTORY_PATH.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    last = rows[-1]
    try:
        return int(last.get("waitlist", ""))
    except ValueError:
        return None


def append_history(timestamp, total, waitlist):
    file_exists = HISTORY_PATH.exists()
    with HISTORY_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "total", "waitlist"])
        writer.writerow([timestamp, total, waitlist])


def main():
    print("Running scraper...")
    scrape_main()

    stats = compute_stats(CSV_PATH)
    timestamp = datetime.now().isoformat(timespec="seconds")
    safe_timestamp = timestamp.replace(":", "").replace("-", "")
    ARCHIVE_DIR.mkdir(exist_ok=True)
    archive_path = ARCHIVE_DIR / f"participants_{safe_timestamp}.csv"
    shutil.copy2(CSV_PATH, archive_path)

    previous_waitlist = load_last_waitlist()
    append_history(timestamp, stats["total"], stats["waitlist"])

    if previous_waitlist is None:
        trend = "no previous data"
    elif stats["waitlist"] < previous_waitlist:
        trend = f"down ({previous_waitlist} -> {stats['waitlist']})"
    elif stats["waitlist"] > previous_waitlist:
        trend = f"up ({previous_waitlist} -> {stats['waitlist']})"
    else:
        trend = f"unchanged ({stats['waitlist']})"

    print(f"Total participants: {stats['total']}")
    print(f"Wait list: {stats['waitlist']} ({trend})")

    if stats["waitlist_by_race"]:
        print("\nWait list by race:")
        for name, count in stats["waitlist_by_race"].most_common():
            print(f"- {name}: {count}")

    if stats["waitlist_by_category"]:
        print("\nWait list by category:")
        for name, count in stats["waitlist_by_category"].most_common():
            print(f"- {name}: {count}")

    print(f"\nSaved history to {HISTORY_PATH}")
    print(f"Archived participants CSV to {archive_path}")


if __name__ == "__main__":
    main()
