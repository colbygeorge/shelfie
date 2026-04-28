# Shelfie - Step 1

A tiny Flask + SQLite home inventory tracker for learning local web app basics.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate   # On Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app run --debug
```

Then open the local URL printed by Flask, usually <http://127.0.0.1:5000>.

## What to try

- Add a few items
- Search for them
- Edit one
- Delete one

## Files

- `app.py` - routes, database helpers, form handling
- `templates/` - HTML templates
- `static/styles.css` - simple styling
- `inventory.db` - created automatically when the app runs
