# BookRaftBot

A Telegram bot that recommends books from an **internal curated catalogue** (110+ real books) using a **weighted, explainable recommendation engine**. Built with Python, deployed with GitHub + Railway, stored in Railway PostgreSQL.

## Limitations (honest)

- The recommendation engine uses **its own curated catalogue**, not a live worldwide book database.
- We do **not** provide availability, pricing, download, or purchase links.
- "Surprise Me" is still personalized (it picks a strong-but-not-top match), never a random unrelated book.
- If fewer than 5 strong matches exist for a user, fewer than 5 are shown — we never pad with unrelated books.
- Languages currently represented in the catalogue: English (primary), plus French, Spanish, German titles. Interface languages: English, French, Spanish, German, Arabic.

## Local run

```bash
git clone <your-repo>
cd bookraftbot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# fill TELEGRAM_BOT_TOKEN and DATABASE_URL
python main.py
```

## Deploy to Railway

1. Push this repo to GitHub.
2. In Railway: **New Project → Deploy from GitHub repo** → select it.
3. **Add PostgreSQL plugin** (Railway → New → Database → PostgreSQL). Railway injects `DATABASE_URL`.
4. In your service → **Variables** → add `TELEGRAM_BOT_TOKEN`.
5. Deploy. The `Procfile` uses a `worker` process (`python main.py`) with long polling — no HTTP port required.
6. Check logs: you should see `BookRaftBot started` and `Starting long polling…`.

## Commands

| Command | Purpose |
|---|---|
| `/start` | Welcome + language |
| `/recommend` | Run questionnaire → 5 weighted recommendations |
| `/surprise` | Personalized surprise pick |
| `/search` | Search title/author/keyword |
| `/mylist` | Reading list |
| `/history` | Recent recommendations |
| `/preferences` | View saved profile |
| `/daily` | Toggle daily 09:00 UTC pick |
| `/language` | Change interface language |
| `/help` | Help |

## Adding books

Append `_b(...)` entries to `catalogue.py`. The recommender picks them up automatically — no engine changes needed.

## Security

- Token and DB URL come only from environment variables.
- SQL is parameterized (asyncpg).
- No user input is `eval`'d; questionnaire answers are stripped and length-capped implicitly by splitting.
- `drop_pending_updates=True` on start to avoid replaying stale updates after redeploys.
