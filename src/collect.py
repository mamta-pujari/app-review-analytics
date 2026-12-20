# collect.py - Phase 1: download Google Play Store reviews and save them in SQLite.
#
# Run these from the app-review-analytics folder (with the venv active):
#     python src/collect.py --check-ids    -> only show the store page info for each app
#     python src/collect.py --test         -> download 1 batch per app into a test database
#     python src/collect.py                -> the full download (takes about 1.5 hours)
#
# We do NOT save userName or userImage: we don't need personal data.

import sqlite3   # built into Python: lets us use a SQLite database file
import sys       # built into Python: lets us read the words typed after the script name
import time      # built into Python: lets us pause (sleep)
from datetime import datetime, timedelta   # for working with dates

from google_play_scraper import Sort, app, reviews   # the library that talks to the Play Store


# ----- Settings (change these if needed) -----

# Our name for the app -> its Play Store ID (the part after "id=" in the store URL)
APPS = {
    "Blinkit": "com.grofers.customerapp",
    "Zepto": "com.zeptoconsumerapp",
    "Swiggy Instamart": "in.swiggy.android.instamart",
}

COUNTRY = "in"          # India
LANG = "en"             # English
BATCH_SIZE = 200        # reviews per request (200 is the maximum)
DAYS_BACK = 365         # only keep reviews from the last 12 months
MAX_REVIEWS_PER_APP = 600000   # safety limit so the script can't run forever
SLEEP_SECONDS = 1       # pause between requests so we don't overload the server

DB_PATH = "data/raw/reviews.db"
TEST_DB_PATH = "data/raw/test_reviews.db"


def check_app_ids():
    """Print basic store info for each app, so we can confirm the IDs are correct."""
    for app_name in APPS:
        app_id = APPS[app_name]
        info = app(app_id, lang=LANG, country=COUNTRY)
        print("==========", app_name, "->", app_id)
        print("  Title:     ", info["title"])
        print("  Developer: ", info["developer"])
        print("  Installs:  ", info["installs"])
        print("  Rating:    ", info["score"])
        print("  Summary:   ", info["summary"])


def create_table(conn):
    """Create the reviews table if it doesn't exist yet.
    review_id is the PRIMARY KEY, so the same review can never be saved twice."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id     TEXT PRIMARY KEY,
            app           TEXT,
            content       TEXT,
            score         INTEGER,
            review_date   TEXT,
            app_version   TEXT,
            thumbs_up     INTEGER,
            reply_content TEXT,
            replied_at    TEXT
        )
    """)
    conn.commit()


def date_to_text(date):
    """Turn a date into text like '2026-03-15 18:30:00'. Empty dates stay empty (None)."""
    if date is None:
        return None
    return date.strftime("%Y-%m-%d %H:%M:%S")


def review_to_row(review, app_name):
    """Pick only the fields we need from one review. (No userName, no userImage.)"""
    version = review["appVersion"]
    if version is None:
        version = review["reviewCreatedVersion"]   # backup field for the app version

    return (
        review["reviewId"],
        app_name,
        review["content"],
        review["score"],
        date_to_text(review["at"]),
        version,
        review["thumbsUpCount"],
        review["replyContent"],
        date_to_text(review["repliedAt"]),
    )


def collect_app(conn, app_name, app_id, cutoff_date, max_batches):
    """Download reviews for one app, newest first, 200 at a time, and save them.

    The Play Store gives back a 'continuation token' with every batch. It is a
    bookmark: we send it with the next request to get the NEXT 200 reviews.
    """
    print("\nCollecting", app_name, "...")
    token = None        # None = no bookmark yet, so we start at the newest review
    total_saved = 0
    batch_number = 0

    while True:
        batch_number = batch_number + 1

        # Ask for the next batch. If the internet hiccups, wait and try once more.
        try:
            batch, token = reviews(app_id, lang=LANG, country=COUNTRY, sort=Sort.NEWEST,
                                   count=BATCH_SIZE, continuation_token=token)
        except Exception as error:
            print("  Request failed, trying again in 10 seconds:", error)
            time.sleep(10)
            batch, token = reviews(app_id, lang=LANG, country=COUNTRY, sort=Sort.NEWEST,
                                   count=BATCH_SIZE, continuation_token=token)

        # Stop if the store has nothing more to give
        if len(batch) == 0:
            print("  No more reviews. Stopping.")
            break

        # Keep only the reviews inside our 12-month window
        rows = []
        reached_old_reviews = False
        for review in batch:
            if review["at"] >= cutoff_date:
                rows.append(review_to_row(review, app_name))
            else:
                reached_old_reviews = True

        # Save them. "INSERT OR IGNORE" skips reviews we already have.
        conn.executemany("INSERT OR IGNORE INTO reviews VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        conn.commit()
        total_saved = total_saved + len(rows)
        print("  batch", batch_number, "- saved", len(rows), "- total", total_saved)

        # Reviews come newest first, so once we see an old one, the rest are older too
        if reached_old_reviews:
            print("  Reached reviews older than 12 months. Stopping.")
            break
        if total_saved >= MAX_REVIEWS_PER_APP:
            print("  Hit the safety limit. Stopping.")
            break
        if max_batches is not None and batch_number >= max_batches:
            print("  Test mode: stopping after", max_batches, "batch.")
            break
        if token is None or token.token is None:
            print("  No bookmark for a next page. Stopping.")
            break

        time.sleep(SLEEP_SECONDS)   # be polite to the server

    return total_saved


def print_summary(conn):
    """Show reviews per app, the date range, and % of reviews that have an app version."""
    query = """
        SELECT app,
               COUNT(*),
               MIN(review_date),
               MAX(review_date),
               ROUND(100.0 * SUM(CASE WHEN app_version IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1)
        FROM reviews
        GROUP BY app
    """
    print("\n===== SUMMARY =====")
    for row in conn.execute(query):
        app_name, count, first_date, last_date, pct_version = row
        print(app_name, "|", count, "reviews |", first_date, "to", last_date,
              "|", pct_version, "% have app_version")


# ----- The script starts running here -----

if "--check-ids" in sys.argv:
    check_app_ids()
else:
    if "--test" in sys.argv:
        db_path = TEST_DB_PATH
        max_batches = 1
    else:
        db_path = DB_PATH
        max_batches = None   # None = no limit on batches

    cutoff_date = datetime.now() - timedelta(days=DAYS_BACK)
    print("Saving to", db_path, "- keeping reviews newer than", cutoff_date.date())

    conn = sqlite3.connect(db_path)
    create_table(conn)
    for app_name in APPS:
        collect_app(conn, app_name, APPS[app_name], cutoff_date, max_batches)
    print_summary(conn)
    conn.close()
