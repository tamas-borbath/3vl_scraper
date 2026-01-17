#!/usr/bin/env python3
import csv
from collections import Counter
from pathlib import Path

CSV_PATH = Path(__file__).with_name("participants.csv")


def compute_stats(csv_path):
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise SystemExit("CSV has no headers.")
        headers = {normalize_header(h): h for h in reader.fieldnames}

        waitlist_key = headers.get("op wachtlijst")
        category_key = headers.get("categorie")
        nationality_key = headers.get("nationaliteit")
        club_key = headers.get("club")
        race_key = headers.get("reeks")

        total = 0
        waitlist = 0
        by_category = Counter()
        by_nationality = Counter()
        by_club = Counter()
        by_race = Counter()
        waitlist_by_category = Counter()
        waitlist_by_race = Counter()

        for row in reader:
            total += 1
            on_waitlist = False
            if waitlist_key and row.get(waitlist_key, "").strip().lower() == "ja":
                waitlist += 1
                on_waitlist = True

            if category_key:
                value = row.get(category_key, "").strip()
                if value:
                    by_category[value] += 1
                    if on_waitlist:
                        waitlist_by_category[value] += 1
            if nationality_key:
                value = row.get(nationality_key, "").strip()
                if value:
                    by_nationality[value] += 1
            if club_key:
                value = row.get(club_key, "").strip()
                if value:
                    by_club[value] += 1
            if race_key:
                value = row.get(race_key, "").strip()
                if value:
                    by_race[value] += 1
                    if on_waitlist:
                        waitlist_by_race[value] += 1

    return {
        "total": total,
        "waitlist": waitlist,
        "by_race": by_race,
        "by_category": by_category,
        "by_club": by_club,
        "by_nationality": by_nationality,
        "waitlist_by_race": waitlist_by_race,
        "waitlist_by_category": waitlist_by_category,
    }


def normalize_header(value):
    return value.strip().lower()


def main():
    if not CSV_PATH.exists():
        raise SystemExit(f"Missing {CSV_PATH}. Run scrape_participants.py first.")

    stats = compute_stats(CSV_PATH)

    print(f"Total participants: {stats['total']}")
    print(f"Wait list: {stats['waitlist']}")

    if stats["waitlist_by_race"]:
        print("\nWait list by race:")
        for name, count in stats["waitlist_by_race"].most_common():
            print(f"- {name}: {count}")

    if stats["waitlist_by_category"]:
        print("\nWait list by category:")
        for name, count in stats["waitlist_by_category"].most_common():
            print(f"- {name}: {count}")

    if stats["by_race"]:
        print("\nTop 10 races:")
        for name, count in stats["by_race"].most_common(10):
            print(f"- {name}: {count}")

    if stats["by_category"]:
        print("\nTop 10 categories:")
        for name, count in stats["by_category"].most_common(10):
            print(f"- {name}: {count}")

    if stats["by_club"]:
        print("\nTop 10 clubs:")
        for name, count in stats["by_club"].most_common(10):
            print(f"- {name}: {count}")

    if stats["by_nationality"]:
        print("\nNationalities:")
        for name, count in stats["by_nationality"].most_common():
            print(f"- {name}: {count}")


if __name__ == "__main__":
    main()
