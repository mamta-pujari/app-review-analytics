# tag_themes.py - Phase 3: tag each clean review with one or more themes.
#
# Run from the app-review-analytics folder (with the venv active):
#     python src/tag_themes.py                       -> tag all reviews + show 50 'other' reviews
#     python src/tag_themes.py --export-validation   -> write the 300-review labelling file
#
# Reads:  table `reviews_clean` and the keyword dictionary in src/themes.py
# Writes: table `review_themes` (review_id, theme, journey_stage)
#         data/raw/other_reviews_sample.csv  (50 random negative reviews with no theme)
#
# One review can have several themes. Then it gets one row per theme in `review_themes`.

import sqlite3
import sys
import pandas as pd

from themes import THEMES, OTHER_THEME, OTHER_STAGE   # our keyword dictionary (src/themes.py)

DB_PATH = "data/raw/reviews.db"
OTHER_SAMPLE_PATH = "data/raw/other_reviews_sample.csv"
VALIDATION_PATH = "data/validation_to_label.csv"


def text_to_words(text):
    """Replace every character that is not a letter or number with a space,
    and put a space at the start and the end.

    Example: "Late delivery!! refund?" -> " late delivery refund "

    Why: now we can search for " late " (with spaces around it), which finds
    the whole word "late" but NOT "chocolate" or "later".
    """
    characters = []
    for character in text:
        if character.isalnum():
            characters.append(character)
        else:
            characters.append(" ")
    words = "".join(characters).split()
    return " " + " ".join(words) + " "


def prepare_keywords():
    """Run every keyword through text_to_words too, so keywords and reviews
    are written the same way. Returns {theme: [" late ", " delay ", ...]}."""
    prepared = {}
    for theme in THEMES:
        prepared[theme] = []
        for keyword in THEMES[theme]["keywords"]:
            prepared[theme].append(text_to_words(keyword))
    return prepared


def find_themes(text, prepared_keywords):
    """Return the list of themes whose keywords appear in this review."""
    words = text_to_words(text)
    found = []
    for theme in prepared_keywords:
        for keyword in prepared_keywords[theme]:
            if keyword in words:
                found.append(theme)
                break   # one matching keyword is enough for this theme
    if len(found) == 0:
        found.append(OTHER_THEME)
    return found


def tag_all_reviews(conn):
    """Tag every review and save the results in the review_themes table."""
    prepared_keywords = prepare_keywords()
    reviews = conn.execute("SELECT review_id, clean_text FROM reviews_clean").fetchall()

    rows = []
    for review_id, clean_text in reviews:
        for theme in find_themes(clean_text, prepared_keywords):
            if theme == OTHER_THEME:
                stage = OTHER_STAGE
            else:
                stage = THEMES[theme]["stage"]
            rows.append((review_id, theme, stage))

    # Start the table fresh each run, then insert all rows
    conn.execute("DROP TABLE IF EXISTS review_themes")
    conn.execute("CREATE TABLE review_themes (review_id TEXT, theme TEXT, journey_stage TEXT)")
    conn.executemany("INSERT INTO review_themes VALUES (?, ?, ?)", rows)
    conn.execute("CREATE INDEX idx_themes_id ON review_themes(review_id)")   # faster lookups
    conn.commit()
    print("Tagged", len(reviews), "reviews.")


def print_summary(conn):
    """How many reviews (and negative reviews) have each theme."""
    total = conn.execute("SELECT COUNT(*) FROM reviews_clean").fetchone()[0]
    total_negative = conn.execute("SELECT SUM(is_negative) FROM reviews_clean").fetchone()[0]

    query = """
        SELECT t.journey_stage, t.theme, COUNT(*), SUM(r.is_negative)
        FROM review_themes t
        JOIN reviews_clean r ON r.review_id = t.review_id
        GROUP BY t.journey_stage, t.theme
        ORDER BY t.journey_stage
    """
    print("\n===== THEME SUMMARY =====")
    print(total, "clean reviews,", total_negative, "negative")
    print("stage | theme | reviews | % of all | % of negative")
    for stage, theme, count, negative_count in conn.execute(query):
        pct_all = round(100 * count / total, 1)
        pct_negative = round(100 * negative_count / total_negative, 1)
        print(stage, "|", theme, "|", count, "|", pct_all, "% |", pct_negative, "%")

    multi = conn.execute("""
        SELECT COUNT(*) FROM (
            SELECT review_id FROM review_themes GROUP BY review_id HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    print("Reviews with 2+ themes:", round(100 * multi / total, 1), "%")
    print("(Percentages add up to more than 100% because a review can have several themes.)")


def show_other_reviews(conn):
    """Show 50 random NEGATIVE reviews that matched no theme, to find missing keywords.
    We look at negative ones because our themes are complaints."""
    sample = pd.read_sql("""
        SELECT r.review_id, r.app, r.score, r.clean_text
        FROM reviews_clean r
        JOIN review_themes t ON r.review_id = t.review_id
        WHERE t.theme = 'other' AND r.is_negative = 1
        ORDER BY RANDOM()
        LIMIT 50
    """, conn)
    sample.to_csv(OTHER_SAMPLE_PATH, index=False)

    print("\n===== 50 RANDOM NEGATIVE 'other' REVIEWS =====")
    number = 1
    for text in sample["clean_text"]:
        print(number, ".", text[:200])
        number = number + 1


def export_validation(conn):
    """Write 300 random reviews (100 per app) with an EMPTY column for each theme.
    You fill in the labels by hand. We never guess them, or the validation is meaningless."""
    try:
        open(VALIDATION_PATH)   # if this works, the file already exists
        print(VALIDATION_PATH, "already exists - not overwriting it, so your labels are safe.")
        return
    except FileNotFoundError:
        pass   # file doesn't exist yet, so carry on and create it

    reviews = pd.read_sql("SELECT review_id, app, score, content FROM reviews_clean", conn)

    parts = []
    for app_name in ["Blinkit", "Zepto", "Swiggy Instamart"]:
        app_reviews = reviews[reviews["app"] == app_name]
        parts.append(app_reviews.sample(100, random_state=42))   # 100 random reviews of this app
    sample = pd.concat(parts)                                    # stack the 3 parts together
    sample = sample.sample(frac=1, random_state=42)              # shuffle so the apps are mixed

    for theme in THEMES:
        sample[theme] = ""   # empty column for you to fill in with 1

    # "utf-8-sig" makes the file open correctly in Excel
    sample.to_csv(VALIDATION_PATH, index=False, encoding="utf-8-sig")
    print("Wrote", len(sample), "reviews to", VALIDATION_PATH)
    print("Put a 1 in each theme column that applies. Leave the rest blank.")


# ----- The script starts running here -----

conn = sqlite3.connect(DB_PATH)
if "--export-validation" in sys.argv:
    export_validation(conn)
else:
    tag_all_reviews(conn)
    print_summary(conn)
    show_other_reviews(conn)
conn.close()
