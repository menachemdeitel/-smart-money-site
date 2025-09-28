# Flask Investment Advisor (Simple Example)

This is a simple, functional example Flask project that includes:
- User authentication (register/login) with SQLite
- Database schema for `users`, `budgets`, and `scores`
- Placeholder email functions and SMTP instructions (via environment variables)
- Simple "advisor" logic and an investment ranking mini-game
- Language selection (set `APP_LANG` environment variable to `en` or `he`)
- Templates limited to the chosen language (templates are organized under `templates/en` and `templates/he`)
- No footer line in templates

## Quick start

1. (Optional) create a virtualenv:
   ```bash
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   pip install -r requirements.txt
   ```

2. Initialize the database:
   ```bash
   export FLASK_APP=app.py
   export FLASK_ENV=development
   # Set language if you want Hebrew (he) or English (en). Default is en.
   export APP_LANG=en
   # (Optional) set SMTP env vars (see .env.example)
   flask run --host=127.0.0.1 --port=5000
   ```
   Then open http://127.0.0.1:5000 and register a user.

3. To initialize DB schema manually:
   ```bash
   python init_db.py
   ```

## Environment variables
- `APP_LANG`: `en` or `he` (decides which templates folder to use)
- `SECRET_KEY`: Flask secret key (recommended to set in production)
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`: for real email sending (placeholders in code)

## Project structure (important files)
- `app.py` - main Flask application
- `models.py` - database schema and helper functions
- `routes.py` - web routes and views
- `init_db.py` - initializes the SQLite database
- `templates/` - language-based template folders
- `static/` - static assets (css)

## Notes
- Email functions are placeholders (`send_email`) and will print to console. Replace with real SMTP code if needed.
- This project is intentionally simple and **not production-ready**. Use proper session management, CSRF protection, and secure email sending for production.


## Extra features added
- Real SMTP sending if `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS` are set (falls back to placeholder print).
- Password reset flow using time-limited tokens (visit `/reset-request`).
- Basic 2FA setup using TOTP (visit `/2fa-setup` after login).
- Simple JSON API endpoints: `/api/budgets` and `/api/scores`.
- Stats image generated with matplotlib at `/stats.png`.
- Unit tests using pytest in `tests/`.

## Run tests
```bash
pytest
```
