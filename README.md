# MotorPool
Educational equipment accountability and readiness prototype. Use fictional data only. BII and PMCS templates are illustrative, not official guidance. No authentication or production deployment support.

## Run locally
1. Install Python 3 and run `python -m pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` if one does not exist. Set SECRET_KEY to a random value (generate with `python -c "import secrets; print(secrets.token_hex(32))"`). PORT defaults to 8980; FLASK_DEBUG=0 disables debugging.
3. Run `python app.py` and open http://127.0.0.1:8980.

SQLite is initialized automatically in data/motorpool.db. Existing equipment records are preserved. Do not commit .env or database files.

## Features
Register/edit vehicles, view profiles, load sample BII templates and record quantities/condition, record inspections, track and resolve maintenance tasks, view fleet and shortage reports, export equipment CSV, and retrieve Auburn weather via Open-Meteo (no API key required). Readiness is manually assigned; inspections do not automatically certify vehicles.

## Architecture
Browser (HTML/CSS/JS) -> Flask routes and validation -> SQLite. Flask also calls Open-Meteo over HTTPS and renders the result using Jinja. POST requests use session-based CSRF tokens and parameterized SQL. JavaScript filters the equipment table locally. Weather failures show a fallback message.

## Demo
Register fictional equipment, edit mileage/status, open its profile, load sample BII, record a shortage and inspection, create and resolve a maintenance task, view reports and download CSV, then open Weather. Explain the request flow and environment configuration without displaying secrets.
# Final-Exam-Project-ISMN-5650-001