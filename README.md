# Quick Commerce Review Analysis

**[View the live dashboard](https://mamta-pujari.github.io/app-review-analytics/)**

I wanted to find out what people complain about most when they use Blinkit, Zepto and Swiggy Instamart, and what these apps should fix first.

To do this, I used 627,885 Google Play reviews from India, from 15 Nov 2025 to 14 Nov 2026. I worked with Python, SQL and Power BI.

## The dashboard

1. The first page shows how the three apps compare overall.

![Overview](7_dashboard/page1.png)

2. The second page shows where customers face problems and which problems are growing.

![Customer Pain Points](7_dashboard/page2.png)

3. The last page is about what to fix first.

![Priority Board](7_dashboard/page3.png)

## What I found

Zepto is clearly behind the other two. Its average rating is 3.36, while Blinkit has 4.11 and Swiggy Instamart has 4.10.

The single most common complaint is customer support. About 1 in 5 bad reviews (1 or 2 stars) mention it. Support and refund complaints are also growing in all three apps.

If I group the complaints by stage, from opening the app to getting help, delivery is the biggest problem. Zepto is the worst here too, with 48.5% of its bad reviews mentioning delivery problems.

One thing that stood out was the replies. Zepto replies to almost every bad review, but 97.3% of those replies use the same text.

## What I would fix first

1. Make it easier to reach a real person in customer support.
2. Show the refund status and expected date inside the app.
3. Check and seal every bag before it leaves the store.
4. Reply to the customer's actual problem instead of sending the same message.

## How I did it

I collected the reviews with Python and saved them in a SQLite database. Then I removed empty reviews, reviews with fewer than 3 words, and other languages. That left 284,316 reviews.

Next, I used keywords to find what each review was about, like refunds or late delivery. I used SQL and Python to see which problems were the biggest and which were growing, and then made the dashboard in Power BI.

## What's in this repo

- `src` - Python scripts for collecting, cleaning and tagging the reviews
- `sql` - the SQL queries
- `notebooks` - analysis and charts
- `data` - a sample of 500 reviews and the result tables
- `7_dashboard` - the Power BI file and screenshots

The full data is too big for GitHub, so I only added a sample. I did not save any user names.

## Things to keep in mind

- Problems were grouped using keywords, so the percentages are estimates. Reviews with unusual wording or spelling may not be counted.
- Unhappy customers may write more reviews than happy ones.
- These are only Google Play reviews, so iPhone users are not included.
