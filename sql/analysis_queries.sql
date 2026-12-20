-- analysis_queries.sql - Phase 4: every SQL question we ask the data.
--
-- How this file is used:
--   notebooks/02_analysis.ipynb reads this file, cuts it into separate queries
--   at each query-name marker line (see below), and runs them one by one.
--
-- Which table each query uses:
--   reviews        = ALL 627,885 reviews. Used for rating numbers (stars, % negative),
--                    because every star rating counts, even a one-word review.
--   reviews_clean  = the 284,316 clean reviews. Used for theme numbers, because
--                    themes need real text.
--   review_themes  = which theme(s) each clean review has (one row per review + theme).
--
-- Time window: reviews from 2025-11-15 to 2026-11-14.
-- November 2025 and November 2026 are only half months, so monthly trends use the
-- full months December 2025 to October 2026.
--
-- New SQL idea used below: WITH ... AS (...) creates a small temporary table
-- (called a CTE) that the rest of the query can use, like a helper variable.


-- name: overview_monthly
-- Page 1 of the dashboard: reviews, average rating and % negative, per app per month.
-- Uses ALL reviews.
SELECT
    app,
    substr(review_date, 1, 7)                                         AS review_month,
    COUNT(*)                                                          AS reviews,
    ROUND(AVG(score), 2)                                              AS avg_rating,
    ROUND(100.0 * SUM(CASE WHEN score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_negative
FROM reviews
GROUP BY app, review_month
ORDER BY app, review_month;


-- name: overview_total
-- Page 1 headline numbers: the same as above, but for the whole 12 months per app.
SELECT
    app,
    COUNT(*)                                                          AS reviews,
    ROUND(AVG(score), 2)                                              AS avg_rating,
    ROUND(100.0 * SUM(CASE WHEN score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_negative
FROM reviews
GROUP BY app
ORDER BY app;


-- name: pain_funnel
-- A. Of each app's negative reviews, what share mentions each stage of the user journey?
-- A review with two themes in the same stage is counted once for that stage (COUNT DISTINCT).
WITH negative AS (
    SELECT review_id, app FROM reviews_clean WHERE is_negative = 1
),
totals AS (
    SELECT app, COUNT(*) AS negative_reviews FROM negative GROUP BY app
)
SELECT
    n.app,
    t.journey_stage,
    COUNT(DISTINCT n.review_id)                                       AS reviews,
    tot.negative_reviews,
    ROUND(100.0 * COUNT(DISTINCT n.review_id) / tot.negative_reviews, 1) AS pct_of_negative
FROM negative n
JOIN review_themes t ON t.review_id = n.review_id
JOIN totals tot      ON tot.app = n.app
GROUP BY n.app, t.journey_stage
ORDER BY n.app, t.journey_stage;


-- name: theme_monthly
-- B. Each month, what share of an app's negative reviews mentions each theme?
-- Full months only (December 2025 to October 2026).
WITH monthly_totals AS (
    SELECT app, review_month, COUNT(*) AS negative_reviews
    FROM reviews_clean
    WHERE is_negative = 1
    GROUP BY app, review_month
)
SELECT
    r.app,
    r.review_month,
    t.theme,
    COUNT(*)                                          AS reviews,
    m.negative_reviews,
    ROUND(100.0 * COUNT(*) / m.negative_reviews, 1)   AS pct_of_negative
FROM reviews_clean r
JOIN review_themes t  ON t.review_id = r.review_id
JOIN monthly_totals m ON m.app = r.app AND m.review_month = r.review_month
WHERE r.is_negative = 1
  AND r.review_month BETWEEN '2025-12' AND '2026-10'
  AND t.theme != 'other'
GROUP BY r.app, r.review_month, t.theme
ORDER BY r.app, t.theme, r.review_month;


-- name: release_versions
-- C. One row per app version: when it was first seen in reviews, how many reviews,
-- average rating and % negative. Uses ALL reviews that have a version.
-- Only versions with at least 100 reviews.
-- Only versions first seen 7+ days after our window starts: older versions were
-- released BEFORE our data begins, so their real release date is unknown.
-- Sorted by first_seen date, NOT by version text ("15.10" would sort before "15.9" as text).
SELECT
    app,
    app_version,
    MIN(review_date)                                                  AS first_seen,
    COUNT(*)                                                          AS reviews,
    ROUND(AVG(score), 2)                                              AS avg_rating,
    ROUND(100.0 * SUM(CASE WHEN score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_negative
FROM reviews
WHERE app_version IS NOT NULL
GROUP BY app, app_version
HAVING COUNT(*) >= 100
   AND MIN(review_date) >= '2025-11-22'
ORDER BY app, first_seen;


-- name: release_themes
-- C. For each app version: what share of its negative clean reviews mentions each theme?
-- Used to see WHICH themes drove a jump in negative reviews.
WITH version_totals AS (
    SELECT app, app_version, COUNT(*) AS negative_reviews
    FROM reviews_clean
    WHERE is_negative = 1 AND app_version IS NOT NULL
    GROUP BY app, app_version
)
SELECT
    r.app,
    r.app_version,
    t.theme,
    COUNT(*)                                          AS reviews,
    v.negative_reviews,
    ROUND(100.0 * COUNT(*) / v.negative_reviews, 1)   AS pct_of_negative
FROM reviews_clean r
JOIN review_themes t  ON t.review_id = r.review_id
JOIN version_totals v ON v.app = r.app AND v.app_version = r.app_version
WHERE r.is_negative = 1
  AND t.theme != 'other'
GROUP BY r.app, r.app_version, t.theme;


-- name: severity_inputs
-- D. The raw counts we need for Severity = Frequency x Intensity x Momentum, per app and theme.
--   theme_reviews      = all clean reviews with this theme (any star rating)
--   one_star_reviews   = how many of those are 1-star            -> Intensity
--   negative_reviews   = negative reviews with this theme         -> Frequency
--   negative_recent    = negative reviews in Aug-Oct 2026         -> Momentum
--   negative_before    = negative reviews in May-Jul 2026         -> Momentum
--   avg_thumbs_up      = average likes on this theme's negative reviews (Reach, optional)
SELECT
    r.app,
    t.theme,
    t.journey_stage,
    COUNT(*)                                                                   AS theme_reviews,
    SUM(CASE WHEN r.score = 1 THEN 1 ELSE 0 END)                               AS one_star_reviews,
    SUM(r.is_negative)                                                         AS negative_reviews,
    SUM(CASE WHEN r.is_negative = 1 AND r.review_month BETWEEN '2026-08' AND '2026-10'
             THEN 1 ELSE 0 END)                                                AS negative_recent,
    SUM(CASE WHEN r.is_negative = 1 AND r.review_month BETWEEN '2026-05' AND '2026-07'
             THEN 1 ELSE 0 END)                                                AS negative_before,
    ROUND(AVG(CASE WHEN r.is_negative = 1 THEN r.thumbs_up END), 2)            AS avg_thumbs_up
FROM reviews_clean r
JOIN review_themes t ON t.review_id = r.review_id
WHERE t.theme != 'other'
GROUP BY r.app, t.theme, t.journey_stage;


-- name: negative_totals
-- D. Total negative clean reviews per app: overall, in Aug-Oct 2026 and in May-Jul 2026.
-- We divide by these to turn counts into shares.
SELECT
    app,
    SUM(is_negative)                                                           AS negative_reviews,
    SUM(CASE WHEN is_negative = 1 AND review_month BETWEEN '2026-08' AND '2026-10'
             THEN 1 ELSE 0 END)                                                AS negative_recent,
    SUM(CASE WHEN is_negative = 1 AND review_month BETWEEN '2026-05' AND '2026-07'
             THEN 1 ELSE 0 END)                                                AS negative_before
FROM reviews_clean
GROUP BY app;


-- name: strengths
-- F. Among happy reviews (4-5 stars), what share mentions each theme, per app?
-- Here a theme is a TOPIC people praise (e.g. late_delivery = "delivery time" -> "super fast").
WITH positive_totals AS (
    SELECT app, COUNT(*) AS positive_reviews
    FROM reviews_clean
    WHERE score >= 4
    GROUP BY app
)
SELECT
    r.app,
    t.theme,
    COUNT(*)                                          AS reviews,
    p.positive_reviews,
    ROUND(100.0 * COUNT(*) / p.positive_reviews, 1)   AS pct_of_positive
FROM reviews_clean r
JOIN review_themes t   ON t.review_id = r.review_id
JOIN positive_totals p ON p.app = r.app
WHERE r.score >= 4
  AND t.theme != 'other'
GROUP BY r.app, t.theme
ORDER BY r.app, pct_of_positive DESC;


-- name: replies
-- Bonus. Every negative review (ALL reviews) with its date and the company's reply.
-- The notebook works out % replied, the median hours to reply, and how many
-- replies are the same copy-paste template.
SELECT app, review_date, replied_at, reply_content
FROM reviews
WHERE score <= 2;
