# Backend — AI Job Match Tracker

Django REST API backend for the AI Job Match Tracker platform.

## Tech Stack

- **Python 3.12+**
- **Django 6.x** — web framework
- **Django REST Framework** — API layer
- **django-cors-headers** — CORS handling
- **python-dotenv** — environment variable loading
- **SQLite** (development) / **PostgreSQL** (production)

## Project Structure

```
backend/
├── config/             # Django project configuration
│   ├── settings/       # Split settings (base, local, test, production)
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── manage.py
├── requirements.txt
└── .env                # Environment variables (not committed)
```

## Getting Started

### 1. Activate the virtual environment

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run database migrations

```bash
python manage.py migrate
```

### 4. Start the development server

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000`.

## Settings

Settings are split by environment:

| File | Purpose |
|------|---------|
| `config/settings/base.py` | Shared settings |
| `config/settings/local.py` | Local development (default) |
| `config/settings/test.py` | Test runner |
| `config/settings/production.py` | Production deployment |

To use a specific settings file:

```bash
DJANGO_SETTINGS_MODULE=config.settings.local python manage.py runserver
```
