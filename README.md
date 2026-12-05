# Northstar — Team Availability Tracker

A polished, responsive team availability dashboard built with **Python, Flask, SQLite, HTML, CSS and vanilla JavaScript**. The project expands the internship task into a small, portfolio-ready team workspace.

## Features
- Live team availability dashboard with total, available, busy and availability-rate metrics.
- Toggle a member between Available and Busy. The boolean value is saved in SQLite through a PATCH API and the interface updates immediately.
- Team directory with search, department and status filters.
- Add, edit and remove team members.
- Recent activity feed and a full activity log.
- Department snapshot, responsive mobile layout and CSV export.
- Seeded demo team so the app is ready to explore immediately.
- JSON API endpoints and a health-check endpoint.

## Requirements
- Python 3.9 or newer
- pip

## Run on Windows (VS Code terminal)
1. Extract the ZIP file.
2. Open the `team-availability-tracker` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```cmd
.venv\Scripts\activate.bat
```

5. Install dependencies and start the app:

```bash
python -m pip install -r requirements.txt
python app.py
```

6. Open **http://127.0.0.1:5000** in your browser.

## Run on macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
Then visit http://127.0.0.1:5000.

## Project structure
```text
team-availability-tracker/
├── app.py                  # Flask routes, validation, SQLite and JSON API
├── requirements.txt
├── README.md
├── .gitignore
├── templates/
│   ├── base.html           # Shared shell, navigation and member modal
│   ├── index.html          # Overview dashboard
│   ├── team.html           # Searchable team directory
│   └── activity.html       # Activity timeline
└── static/
    ├── style.css           # Responsive design system
    └── app.js              # Fetch API, toggles, filters and modal actions
```

`team_tracker.db` is created automatically on first run. The database is intentionally not included in the ZIP; the app seeds demo records on first launch. To reset demo data, stop the server, delete `team_tracker.db`, and run `python app.py` again.

## API reference
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/stats` | Dashboard counts and department summary |
| POST | `/api/members` | Create a team member |
| PATCH | `/api/members/<id>/availability` | Update the boolean availability state |
| PUT | `/api/members/<id>` | Edit a member |
| DELETE | `/api/members/<id>` | Remove a member |
| GET | `/export.csv` | Download team data as CSV |
| GET | `/health` | Service health check |

### Example: change availability
```bash
curl -X PATCH http://127.0.0.1:5000/api/members/1/availability \
  -H "Content-Type: application/json" \
  -d '{"available":false}'
```

## How the main task works
1. The browser renders each member's current `available` boolean from SQLite.
2. When a switch changes, JavaScript sends a `PATCH` request to the Flask API.
3. Flask validates that `available` is a boolean and updates the SQLite row.
4. Flask returns the updated member as JSON.
5. JavaScript updates the status pill and switch state in the UI. The activity log records the change.

This is the core state-synchronization requirement from the internship task.

## Interview talking points
- **Frontend/backend communication:** Fetch API with JSON requests and responses.
- **State synchronization:** UI reflects the server-confirmed boolean value.
- **Persistence:** SQLite stores members and activity across restarts.
- **Data integrity:** required-field validation and unique email constraint.
- **REST design:** separate endpoints for create, update, delete, stats and health.
- **UX:** filtering, feedback toasts, responsive layout and empty states.

## Before deploying publicly
This is a local portfolio/demo app, not a production deployment. Add authentication and authorization, CSRF protection, secure secret management, production WSGI hosting, HTTPS, rate limiting and stronger audit controls before exposing it to the internet. Set `debug=False` in production.
