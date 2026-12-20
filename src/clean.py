# clean.py - Phase 2: clean the raw reviews and save them as a new table.
#
# Run from the app-review-analytics folder (with the venv active):
#     python src/clean.py
#
# Reads:  table `reviews`        in data/raw/reviews.db   (from collect.py)
# Writes: table `reviews_clean`  in data/raw/reviews.db
#         data/processed/cleaning_log.csv   (rows removed per step - for the README)
#         data/sample/reviews_sample.csv    (500 random clean rows - this one goes on GitHub)
#
# Cleaning steps:
#   1. Remove duplicate review_ids
#   2. Remove emoji-only / empty reviews
#   3. Remove reviews with fewer than 3 words
#   4. Remove reviews that are not English or Hinglish
#   5. Make a lowercase `clean_text` column and fix common misspellings
#   6. Add the columns has_version, review_month, is_negative
#
# We keep the original `content` column as it is, so we can quote real reviews later.

import re        # built into Python: "regular expressions", used here only for whole-word replacing
import sqlite3
import pandas as pd

DB_PATH = "data/raw/reviews.db"
LOG_PATH = "data/processed/cleaning_log.csv"
SAMPLE_PATH = "data/sample/reviews_sample.csv"

MIN_WORDS = 3
MIN_ENGLISH_LETTER_SHARE = 0.8   # at least 80% of the letters must be a-z

# Common misspellings found in our reviews -> correct spelling.
# (For example "sarvice" appears about 1,700 times and "delevery" about 1,500 times.)
MISSPELLINGS = {
    "refnd": "refund", "refun": "refund", "refand": "refund", "refend": "refund",
    "rifund": "refund", "refond": "refund", "refound": "refund",
    "delevery": "delivery", "dilivery": "delivery", "delievery": "delivery",
    "delivary": "delivery", "deliverey": "delivery", "dilevery": "delivery",
    "develiry": "delivery",
    "deliverd": "delivered", "delievered": "delivered", "delevered": "delivered",
    "dilivered": "delivered",
    "peyment": "payment", "payement": "payment", "paymant": "payment",
    "paymet": "payment", "paymnt": "payment", "pyment": "payment",
    "coustomer": "customer", "costomer": "customer", "custmer": "customer",
    "custumer": "customer", "castomer": "customer", "cutomer": "customer",
    "sarvice": "service", "survice": "service", "sevice": "service",
    "servise": "service", "servic": "service", "sirvice": "service",
    "suport": "support", "supprt": "support",
    "responce": "response",
    "oder": "order", "ordar": "order", "ordr": "order",
    "cancle": "cancel", "cancell": "cancel", "cancal": "cancel",
    "cencel": "cancel", "cancil": "cancel",
    "recieved": "received", "recived": "received", "recevied": "received",
    "prodect": "product", "prodact": "product", "produt": "product", "pruduct": "product",
    "damged": "damaged", "dameged": "damaged", "demaged": "damaged",
    "expried": "expired", "expaired": "expired", "expair": "expired",
    "rotton": "rotten", "roten": "rotten",
    "qwality": "quality", "qulity": "quality", "quility": "quality",
    "avaliable": "available", "avilable": "available", "availble": "available",
    "hadling": "handling", "handeling": "handling",
    "mony": "money", "acount": "account",
    "wrost": "worst", "worest": "worst",
    "usless": "useless", "pathatic": "pathetic",
    "experiance": "experience", "experince": "experience", "exprience": "experience",
}


# ----- Small helper functions. Each one looks at the text of ONE review. -----

def has_letters_or_numbers(text):
    """True if the text has at least one letter or number. Emoji-only text has none."""
    for character in text:
        if character.isalnum():
            return True
    return False


def count_words(text):
    """Count the words that have at least one letter or number (so a lone emoji isn't a word)."""
    count = 0
    for word in text.split():
        if has_letters_or_numbers(word):
            count = count + 1
    return count


def english_letter_share(text):
    """What share of the letters are plain English letters a-z?
    English and Hinglish (Hindi typed in English letters) score high.
    Reviews written in Hindi script (or other scripts) score low."""
    total_letters = 0
    english_letters = 0
    for character in text:
        if character.isalpha():
            total_letters = total_letters + 1
            if character.isascii():
                english_letters = english_letters + 1
    if total_letters == 0:
        return 0
    return english_letters / total_letters


def lowercase_and_tidy(text):
    """Lowercase the text and turn line breaks / double spaces into single spaces."""
    text = text.lower()
    words = text.split()
    return " ".join(words)


def fix_misspellings(text):
    """Replace each misspelled word with the correct word.
    \\b means 'word edge', so "oder" is fixed but "border" and "older" are not touched."""
    for wrong in MISSPELLINGS:
        if wrong in text:   # quick check first, so this runs fast
            right = MISSPELLINGS[wrong]
            text = re.sub(r"\b" + wrong + r"\b", right, text)
    return text


# ----- Main cleaning steps -----

conn = sqlite3.connect(DB_PATH)
df = pd.read_sql("SELECT * FROM reviews", conn)
df["content"] = df["content"].fillna("")   # treat missing text as empty text

log = []   # we write down each step's numbers here
print("Starting rows:", len(df))

# Step 1: duplicates
rows_before = len(df)
df = df.drop_duplicates(subset="review_id")
log.append(["1. Remove duplicate review_ids", rows_before, rows_before - len(df), len(df)])

# Step 2: emoji-only or empty
rows_before = len(df)
df = df[df["content"].apply(has_letters_or_numbers)]
log.append(["2. Remove emoji-only / empty reviews", rows_before, rows_before - len(df), len(df)])

# Step 3: fewer than 3 words
rows_before = len(df)
df = df[df["content"].apply(count_words) >= MIN_WORDS]
log.append(["3. Remove reviews with < 3 words", rows_before, rows_before - len(df), len(df)])

# Step 4: not English / Hinglish
rows_before = len(df)
df = df[df["content"].apply(english_letter_share) >= MIN_ENGLISH_LETTER_SHARE]
log.append(["4. Remove non-English/Hinglish reviews", rows_before, rows_before - len(df), len(df)])

# Step 5: lowercase + fix misspellings
df = df.copy()   # avoids a pandas warning about changing a filtered table
tidy_text = df["content"].apply(lowercase_and_tidy)
df["clean_text"] = tidy_text.apply(fix_misspellings)
reviews_fixed = (df["clean_text"] != tidy_text).sum()
log.append(["5. Lowercase + fix misspellings (" + str(reviews_fixed) + " reviews fixed)",
            len(df), 0, len(df)])

# Step 6: helper columns (1 = yes, 0 = no)
df["has_version"] = df["app_version"].notna().astype(int)
df["review_month"] = df["review_date"].str[:7]          # '2026-03-15 ...' -> '2026-03'
df["is_negative"] = (df["score"] <= 2).astype(int)      # 1 or 2 stars = negative

# Print the log
for step in log:
    print(step[0], "| removed:", step[2], "| rows left:", step[3])

# Save the clean table (replacing any older version of it)
columns = ["review_id", "app", "content", "clean_text", "score", "is_negative",
           "review_date", "review_month", "app_version", "has_version",
           "thumbs_up", "reply_content", "replied_at"]
df = df[columns]
df.to_sql("reviews_clean", conn, if_exists="replace", index=False)
# An index makes lookups by review_id much faster (like the index at the back of a book)
conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_clean_id ON reviews_clean(review_id)")
conn.commit()

# Save the log and a 500-row sample. random_state=42 gives the same sample every run.
log_table = pd.DataFrame(log, columns=["step", "rows_before", "rows_removed", "rows_after"])
log_table.to_csv(LOG_PATH, index=False)
df.sample(500, random_state=42).to_csv(SAMPLE_PATH, index=False)

# Summary per app, using SQL
print("\n===== CLEAN DATA SUMMARY =====")
summary = pd.read_sql("""
    SELECT app,
           COUNT(*)                            AS clean_reviews,
           ROUND(100.0 * AVG(is_negative), 1)  AS pct_negative,
           ROUND(100.0 * AVG(has_version), 1)  AS pct_with_version,
           ROUND(AVG(score), 2)                AS avg_score
    FROM reviews_clean
    GROUP BY app
""", conn)
print(summary)
print("Total clean reviews:", len(df))
conn.close()
