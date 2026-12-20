"""
themes.py - the keyword dictionary used to tag reviews with themes.

This is the file to edit when you want to add or remove keywords.
Nothing else needs to change: just re-run `python src/tag_themes.py`.

How matching works (see tag_themes.py):
  - Reviews are matched on `clean_text` (already lowercase, misspellings fixed).
  - Each keyword must match as WHOLE words. "late" matches "very late delivery"
    but NOT "chocolate" or "later". So list each word form you want:
    "delay", "delayed", "delays".
  - Multi-word phrases are fine: "out of stock", "paisa kat gaya".
  - Write keywords in lowercase.
  - One review can match several themes (multi-label).
  - A review that matches no theme gets the theme "other".

Design rule: each theme should map to ONE team that could fix it.
That's why item_quality (sourcing/category team) is separate from
wrong_damaged_item (warehouse picking/packing team).

Changelog:
  Round 1: starter keywords from the project brief.
  Round 2: after reading 50 unmatched negative reviews and measuring how many
           unmatched reviews each candidate keyword would catch:
           - added delivery_partner, order_cancellation, item_quality themes
           - coupons/discounts folded into pricing_fees
           - broader words added (payment, price, minutes, location, complaint...)
  Round 3: clear-cut misses from a second sample of 50 unmatched reviews
           (charges/platform fees, cash on delivery, wrong products, delivery man),
           plus new misspellings fixed in clean.py (dilevery, hadling, expair).
"""

THEMES = {
    "login_otp": {
        "stage": "1. Onboarding",
        "keywords": [
            "otp", "login", "log in", "sign up", "signup", "verify", "verification",
            "account",
        ],
    },
    "availability_search": {
        "stage": "2. Discovery",
        "keywords": [
            "not available", "unavailable", "out of stock", "search",
            "nahi mila", "nhi mila",
            # round 2: area / store coverage
            "location", "serviceable", "not serviceable", "unserviceable",
            "store closed", "store is closed",
        ],
    },
    "pricing_fees": {
        "stage": "3. Checkout",
        "keywords": [
            "handling fee", "handling charge", "handling charges",
            "delivery fee", "delivery charge", "delivery charges",
            "expensive", "overpriced", "surge",
            "mehenga", "mehnga", "mahanga",
            # round 2: price perception
            "price", "prices", "high price", "costly", "mrp",
            "overcharged", "overcharging", "overcharge", "extra charge", "extra charges",
            # round 2: coupons / discounts / offers
            "coupon", "coupons", "discount", "discounts", "offer", "offers", "cashback",
            # round 3
            "charge", "charges", "hidden charges", "surcharge", "platform fee",
            "platform fees", "rates",
        ],
    },
    "payment_failure": {
        "stage": "4. Payment",
        "keywords": [
            "payment failed", "payment fail", "money deducted", "amount deducted",
            "deducted", "paisa kat gaya", "paise kat gaye", "upi",
            # round 2
            "payment", "payments", "unpaid", "payment option",
            # round 3: cash on delivery + "pay" phrasing
            "cash on delivery", "pay on delivery", "cod",
            "pay failed", "paid twice", "pay twice",
        ],
    },
    "late_delivery": {
        "stage": "5. Delivery",
        "keywords": [
            "late", "delay", "delayed", "delays",
            "10 min", "10 mins", "10 minutes",
            "der se", "never came", "not delivered",
            # round 2: time words
            "min", "mins", "minute", "minutes", "hour", "hours",
            "on time", "waiting", "waited",
        ],
    },
    "wrong_damaged_item": {
        "stage": "5. Delivery",
        "keywords": [
            "wrong item", "wrong items", "wrong product", "missing", "damaged", "broken",
            # round 2: missing / different / packing
            "not received", "didn't receive", "did not receive", "never received",
            "different item", "different product", "less quantity",
            "leaked", "leaking", "packing", "packaging",
            # round 3
            "wrong products", "wrong things", "wrong order", "less weight",
        ],
    },
    "item_quality": {
        "stage": "5. Delivery",
        "keywords": [
            # round 2: new theme (expired, rotten, kharab moved here from wrong_damaged_item)
            "quality", "poor quality", "bad quality", "fresh", "not fresh",
            "stale", "spoiled", "rotten", "expired", "expiry", "smell", "smelly",
            "kharab",
        ],
    },
    "delivery_partner": {
        "stage": "5. Delivery",
        "keywords": [
            # round 2: new theme
            "delivery boy", "delivery boys", "delivery partner", "delivery guy",
            "delivery person", "rider", "riders",
            "rude", "behaviour", "behavior", "attitude",
            "misbehave", "misbehaved", "harassment", "harassed",
            # round 3
            "delivery man", "delivery boy's",
        ],
    },
    "order_cancellation": {
        "stage": "6. Post-order",
        "keywords": [
            # round 2: new theme
            "cancel", "cancels", "cancelled", "canceled",
            "cancelling", "canceling", "cancellation",
        ],
    },
    "refund": {
        "stage": "6. Post-order",
        "keywords": [
            "refund", "refunded", "return", "returned", "not credited",
            "wapas", "wapis",
        ],
    },
    "customer_support": {
        "stage": "7. Support",
        "keywords": [
            "support", "customer care", "customer service", "chat", "agent",
            "agents", "no response", "bot", "chatbot",
            # round 2
            "complaint", "complaints", "complain", "complained",
        ],
    },
    "app_performance": {
        "stage": "Throughout",
        "keywords": [
            "crash", "crashes", "crashing", "slow", "hang", "hangs", "hanging",
            "bug", "bugs", "glitch", "update",
        ],
    },
}

# Theme given to reviews that match none of the keywords above.
OTHER_THEME = "other"
OTHER_STAGE = "Unclassified"
