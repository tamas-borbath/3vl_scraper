# 3VL participants scraper

Scraper + monitor for the paged participants table, with waitlist tracking.

## Setup

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m playwright install
```

## Configure the race URL

Edit `config.json` and set the `url` field:

```json
{
  "url": "https://triatlon.isbapp.be/ords/f?p=114:100:0:::100:P100_COMP:22804&cs=119097927954B57B00EBD3821987CE2A0"
}
```

If `config.json` is missing or invalid, the default URL in
`scrape_participants.py` is used.

## Run

```bash
python scrape_participants.py
```

Output: `participants.csv` in the same folder.

## Analyze

```bash
python analyze_participants.py
```

Prints totals, waitlist count, and breakdowns.

## Monitor (daily)

```bash
python monitor_waitlist.py
```

This will:
- Run the scraper
- Recompute stats
- Append to `waitlist_history.csv`
- Archive the full `participants.csv` to `history/participants_YYYYMMDDTHHMMSS.csv`
- Print whether the waitlist went up or down since the last run

### Cron example

Edit crontab:

```bash
crontab -e
```

Add a daily run (07:00):

```cron
0 7 * * * /home/tamas-borbath/Docker/3vl_scraper/.venv/bin/python /home/tamas-borbath/Docker/3vl_scraper/monitor_waitlist.py >> /home/tamas-borbath/Docker/3vl_scraper/monitor.log 2>&1
```

## Privacy and GitHub

To avoid pushing personal data, the repo ignores:
- `participants.csv`
- `waitlist_history.csv`
- `history/` archives
- `example_website/` (contains sample HTML with personal data)

Make sure these files are not committed before pushing.

## Notes

If pagination or table detection fails, adjust selectors at the top of
`scrape_participants.py` (the `NEXT_BUTTON_SELECTORS` list or `pick_table`).
