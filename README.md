# Idea Forge (Basic Flask + MySQL)

A simple, beginner-friendly CRUD app with Flask and MySQL.

## Features
- Ideas CRUD (list, view, create, edit, delete)
- Categories (list, create)
- Teams (list, create)
- Bootstrap UI with minimal CSS/JS

## Requirements
- Python 3.10+
- MySQL Server

## Setup
1. Create and activate a virtual environment (Windows PowerShell):
```
python -m venv .venv
.\.venv\Scripts\activate
```

2. Install dependencies:
```
pip install -r requirements.txt
```

3. Configure environment variables (PowerShell):
```
$env:DB_HOST = "127.0.0.1"
$env:DB_USER = "root"
$env:DB_PASSWORD = "your_password"
$env:DB_NAME = "idea_forge"
$env:SECRET_KEY = "dev-secret"
```

4. Initialize database:
```
mysql -u %DB_USER% -p -h %DB_HOST% < schema.sql
```
If the above doesn't pick env vars, just run:
```
mysql -u root -p -h 127.0.0.1 < schema.sql
```

5. Run the app:
```
python app.py
```
Visit http://127.0.0.1:5000

## Pages (7-8 pages)
- Home: `/`
- Ideas list: `/ideas`
- Idea detail: `/ideas/<id>`
- Idea create/edit: `/ideas/new`, `/ideas/<id>/edit`
- Categories list/create: `/categories`, `/categories/new`
- Teams list/create: `/teams`, `/teams/new`

## Notes
- Keep it simple; no ORM, just mysql-connector.
- You can safely delete and recreate entries.
