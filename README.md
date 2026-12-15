# Food Diary App

The `fooddiaryweb.py` Streamlit app stores each user's food entries in a
separate PostgreSQL database, such as a free [Neon](https://neon.com/) project.
Users can create an account, log in, and add, edit or delete their own entries.
The app also shows each date's total calories in a daily summary. Passwords are
stored as salted PBKDF2 hashes, not plaintext.

## Setup

1. Create a Neon project on the free plan and copy its PostgreSQL connection
   string from the Neon dashboard. Keep the SSL settings in that string.
2. Install the dependencies:
   ```bash
   pip install -r requirements_clean.txt
   ```
3. Configure `DATABASE_URL` with the connection string. The Neon CLI stores
   local connection strings in the gitignored `.env.local` file, which the app
   loads automatically. Alternatively, for local Streamlit use, put it in
   `.streamlit/secrets.toml` (also gitignored):
   ```toml
   DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require"
   ```
   An environment variable takes precedence over `.env.local`, which takes
   precedence over Streamlit secrets. Never commit the URL.
4. Run:
   ```bash
   streamlit run fooddiaryweb.py
   ```
   For Streamlit Community Cloud, select `fooddiaryweb.py` as the entry point
   and add the same `DATABASE_URL` setting in the app's secrets settings.
5. Create an account and log in. The app creates its PostgreSQL tables on first
   use. The connection must have permission to create tables.

## Calorie estimates

To use **Calculate Calories**, create an [OpenRouter API key](https://openrouter.ai/keys)
and set `OPENROUTER_API_KEY` in the environment, `.env.local`, or Streamlit
secrets. On Streamlit Community Cloud, add it under the app's **Settings →
Secrets**, alongside `DATABASE_URL`:
```toml
DATABASE_URL = "your Neon connection string"
OPENROUTER_API_KEY = "your OpenRouter API key"
```
The app uses OpenRouter's `nvidia/nemotron-3.5-lightning:free` model with
reasoning disabled so the response budget is available for the calorie
estimate. Free model availability and rate limits may vary. Clicking the
button sends the food description to OpenRouter and its selected model
provider.

Include a portion size for a better estimate. The number is approximate and
can be edited before adding or updating the record; it is not medical advice.
Without an API key, calories can still be entered manually.

## Persistence and security

- The hosted database is independent of the app's filesystem. This version
  starts with an empty database; old local records are not imported.
  Other scripts in this repository may still use SQLite.
- Free hosting is not a guarantee against deletion or data loss. Make regular,
  independent PostgreSQL backups (for example with `pg_dump`) and test
  restores. Neon free-plan quotas can temporarily suspend access; check the
  [current limits](https://neon.com/faqs/free-plan-limits-and-quotas).
- Manual deletion remains available and deletes the selected record.
- **Keep Current Week** deletes the signed-in user's entries outside the current
  Monday-to-Sunday week, using Sydney local time.
- Logins are held in the Streamlit session and may require signing in again
  after a reload or disconnect. There is no password recovery or login rate
  limiting; do not expose this app publicly without additional authentication
  and abuse protection. Database administrators can access all records.
