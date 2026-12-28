# AI Smart Task Planner

A student/project task-management application with a responsive Flask dashboard, secure account login, per-user SQLite storage, task CRUD, explainable smart-priority recommendations, overdue/upcoming views, progress analytics, and CSV export. The original command-line planner and its scheduling/AI modules are retained.

## Run the web application (beginner steps)

### Windows
1. Install Python 3.10 or newer from https://www.python.org/downloads/ and enable **Add Python to PATH**.
2. Extract the project ZIP.
3. Open the extracted `ai_smart_task_planner` folder in VS Code.
4. Double-click `run_web.bat`, or open VS Code Terminal in this folder and run:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python webapp.py
```

5. Open http://127.0.0.1:5000 in your browser.
6. Create an account. Use your own email and a password with at least 8 characters.
7. Add tasks, edit them, mark them complete, filter/search, and export your tasks with **Export CSV**.

### Ubuntu / Linux / WSL

```bash
chmod +x run_web.sh
./run_web.sh
```

Then open http://127.0.0.1:5000.

The SQLite database is created automatically as `smart_planner.db` in the project folder. It is excluded from Git by `.gitignore`. Back it up if you need to preserve local task records.

## Features mapped to the PFAI requirements

| PFAI part | Implementation |
|---|---|
| 1. Task dataset and schema | SQLite `users` and `tasks` tables; documented schema; 12 clearly labelled synthetic examples in `data/sample_tasks.csv`. |
| 2. UI/UX and dashboard | Responsive dashboard, task list, search, status/priority filters, priority labels, due dates, overdue/upcoming panels, progress summary. |
| 3. Login and signup | Registration, login, logout, protected dashboard, user-specific data, Werkzeug PBKDF2 password hashing; no plaintext passwords. |
| 4. Task workflow | Create, view, edit, delete, category, due date, effort, status, mark done/reopen. SQL queries are scoped to the signed-in user. |
| 5. Smart prioritization | Transparent score based on selected priority, importance, deadline urgency, and effort. A reason is shown for every task. |
| 6. Reminders and analytics | In-app overdue/upcoming lists, completed/open/overdue counts, completion percentage, CSV export. Reminders are shown when the dashboard is opened; no email/push notification is claimed. |
| 7. GitHub | README, `.gitignore`, and commit guidance included. Remote push, collaborator invitation, and invitation screenshot require the student's own GitHub account and are not fabricated. |

## Smart priority calculation

The web app calculates a score as follows:

- User priority: low 5, medium 15, high 30, urgent 45.
- Importance: importance rating (1–5) multiplied by 3.
- Deadline urgency: overdue 30; due today 25; within 2 days 20; within 7 days 12; within 14 days 4; otherwise 0. A missing deadline adds 0.
- Effort adjustment: +5 for 30 minutes or less; +2 for 31–60 minutes; otherwise 0.

The app labels the score as urgent (75+), high (55–74), medium (30–54), or low (below 30). It displays the factors behind the recommendation. This is a transparent rule-based decision-support method, not a trained ML model or a guarantee that a task will be completed.

## Dataset, source, and license

The included sample dataset is **synthetic**, created for development and testing; it contains 12 fictional task records and 4 fictional owner identifiers. No real student information is included. Fields are: task ID (integer), title (string), description (string), category (string), priority (categorical), importance (integer 1–5), due date (ISO date or missing), estimated effort (integer minutes), status (categorical), and owner (synthetic identifier).

The project requirements permit a clearly labelled self-created synthetic task dataset. The examples are not represented as real observations and are not used to claim model training or predictive accuracy. Missing due dates are retained as valid records and receive no deadline-urgency points. The project code is MIT licensed; the synthetic sample data is provided for educational use under the same project license.

The PFAI handout also suggests Microsoft MS-LaTTE and the Mendeley Jira Task Dataset. These are optional external sources; this implementation does not claim to have downloaded or trained on either dataset. If one is adopted later, check its source terms and license and update the dataset documentation.

## Database schema

- `users`: id, name, email (unique), password_hash, created_at.
- `tasks`: id, user_id (foreign key), title, description, category, priority, importance, due_date, estimated_minutes, status, created_at, completed_at.

The application enables SQLite foreign keys and indexes tasks by owner and deadline. Passwords are hashed with Werkzeug's password hashing helpers. All task read/update/delete operations include the current user's ID.

## Testing

The original CLI project includes 120 unit tests. Run them with:

```bash
python -m unittest discover -s tests -t . -v
```

The web-app tests are in `tests/test_webapp.py` and cover signup/protected access, create/complete/reopen/delete, overdue tasks, missing deadlines and CSV export, and duplicate registration. Install `requirements.txt` first to run the web tests. Also manually test on a small and mobile browser window.

## Libraries and purpose

- Python: application logic.
- Flask: HTTP routes, sessions, templates, and web application.
- SQLite (`sqlite3`): persistent relational storage; included with Python.
- Werkzeug: secure password hashing and verification (installed with Flask).
- HTML/CSS/JavaScript: responsive interface and client-side search/filter.
- `csv`, `datetime`, `pathlib`, `sqlite3`: Python standard-library export, date handling, paths, and database access.

## GitHub submission steps

GitHub actions must be performed while logged in to the student's own account:

```bash
git init
git add .
git commit -m "Build AI Smart Task Planner web application"
git commit --allow-empty -m "Document project testing and submission"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ai-smart-task-planner.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username and use the actual repository URL. On GitHub, open **Settings → Collaborators → Add people**, invite `malaikarajpoot523@gmail.com`, and capture a screenshot showing the invitation. Do not claim that the repository was pushed or invitation sent until you complete these account actions.

## Security and deployment notes

Before deployment, set a long random `SECRET_KEY` environment variable and use HTTPS. The included fallback secret is for local coursework demonstration only. Add CSRF protection, rate limiting, secure cookie settings, and production hosting configuration before public deployment. Do not commit the database, passwords, or personal task data.

## Original CLI planner

The original offline command-line planner remains available:

```bash
python -m smart_planner --help
```

See `docs/` for the original CLI usage, scoring, scheduling, architecture, and optional AI integration.
