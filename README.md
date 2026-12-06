# CollegeHub

CollegeHub is a role-based academic workspace built with React, Vite, Tailwind CSS and Flask. The interface uses locally bundled DM Sans and Instrument Serif, an original campus illustration, Lucide icons and a Recharts classroom activity chart. All academic data comes from the API.

## Run on Windows with local MySQL

From the CollegeHub project folder (the one containing `backend` and `frontend`), open PowerShell. Start your MySQL 8.0.18+ server on `localhost:3306` and stop any running CollegeHub process with Ctrl+C before the one-time setup.

Build the frontend once after cloning. With Node.js installed, run:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
Set-Location ..
```

```powershell
Set-Location backend
python -m pip install -r requirements.txt
python setup_mysql.py
python run_demo.py
```

Enter the MySQL **root** password only at the hidden prompt from `setup_mysql.py`. Setup creates the `collegehub` schema and a local `collegehub_app` account with a generated password and permissions scoped to that schema. Flask connects as `collegehub_app`. The connection string is saved in the Git-ignored `backend/.env`. Keep that file and the files under `backend/instance` private.

Setup runs the existing Alembic migrations and copies the local SQLite demo into an empty MySQL database. It keeps IDs, relationships, password hashes, and material filenames. Uploaded files are served from `backend/instance/local-demo/uploads`, and `backend/instance/local-demo/collegehub.db` remains your backup. If MySQL has records, setup reports table counts and stops for review. If the app account and `.env` are already configured and the target is empty, run `python setup_mysql.py --import-only` to retry the migration and import using the app account.

Open **http://127.0.0.1:5050**. Sign in as **teacher@collegehub.test** with your current password. If you still use the generated demo password, open `backend/instance/local-demo/demo-password.txt` privately. The other demo roles are `student`, `hod`, and `principal` at `collegehub.test`.

For later starts, run `python run_demo.py` from `backend`. The launcher applies pending migrations and reports the database type on startup. A configured MySQL connection must succeed for Flask to start. A fresh checkout with no `DATABASE_URL` starts the local SQLite demo.

In **MySQL Workbench**, open your local MySQL connection to `localhost:3306`. Refresh **Schemas**, then expand **collegehub**, then **Tables**. Look for `users`, `assignments`, `materials`, `classrooms`, and `alembic_version`. Right-click a table and choose **Select Rows - Limit 1000** to inspect it.

## Architecture and guided walkthrough

| Phase | Main files | How it works and how to try it |
| --- | --- | --- |
| Schema and seed | backend/app/models.py, backend/migrations/, backend/app/seed.py | Alembic creates tables, indexes and foreign keys. Seed inserts example accounts, classrooms, valid downloadable PDFs and relative deadlines. |
| Authentication | backend/app/__init__.py, routes.py, frontend/src/services/api.js | Flask verifies JWTs and checks the current account on protected requests. Login as a student, open My profile, then sign out. Logout stores the revoked token ID. |
| Authorization | backend/app/access.py | Scoped queries apply to lists, details, downloads and writes. Compare the student view with the principal dashboard. |
| Academic workflows | backend/app/services.py, routes.py | Role-specific writes validate fields and membership before commit. As a teacher create an assignment. Sign in as a student in the same classroom to see it. |
| Interface | frontend/src/main.jsx, components/shared.jsx, pages/Dashboard.jsx, pages/Records.jsx, style.css | React Router renders the workspace. Axios fetches records. The dashboard combines counts, upcoming dates, recent resources and notices. Resource pages support search, relevant status filters and role-specific actions. |

### Relational design

- **departments** has many users and classrooms. Principal accounts can have no department. Email and department names are unique.
- **classrooms** holds academic year, semester and section. **classroom_teachers** and **enrollments** are many-to-many join tables, each with a composite primary key.
- **materials**, **assignments** and **exams** point to a classroom and an author. Files live outside public web assets. Material rows hold the generated storage name and download name.
- **announcements** may have department and classroom scope. **events** can be institution-wide or departmental.
- **doubts** records the classroom, student author, assigned teacher, privacy and status. **doubt_replies** links each response to its doubt and teacher.
- **revoked_tokens** records signed-out JWT IDs. Account deactivation also blocks existing sessions.
- A teacher's classroom assignment and a student's enrollment are checked against the current database. Students can resolve their own doubts. Public doubts accept answers from assigned classroom teachers. Private threads are available only to their author and designated teacher, including on administrative accounts.
- Homework labels describe the due date. This version tracks homework publication and deadlines, without per-student submission tracking.

### API reference

All paths begin with /api. Send a JSON object for writes except file uploads. Protected calls use an Authorization header with a Bearer access token.

| Resource | Operations |
| --- | --- |
| /auth/login, /auth/me, /auth/logout | POST email/password for token and user, GET current user, POST to revoke current token |
| /dashboard | GET statistics, agenda, classroom activity, materials and notices |
| /departments, /users, /classrooms | GET collection or /id, POST create, PUT /id edit. Deactivate a user with active=false. Classroom edits accept teachers and students as arrays of user IDs. |
| /materials | GET collection or /id, POST multipart document, PUT /id metadata, DELETE /id. GET /id/download streams the authorized document. |
| /assignments, /announcements, /events, /exams | GET collection or /id, POST create, PUT /id update, DELETE /id when authorized |
| /doubts | GET collection or /id, POST to ask. POST /id/replies with body to answer, POST /id/resolve to close. |

Lists support page and per_page (up to 100) and return items, total and pages. Class-bound resources accept classroom_id as a list filter. For a PUT, send the full editable fields. Department and role stay fixed on existing accounts, and class-bound content stays in its original classroom. Creation returns 201, deletion returns 204. Validation returns 400, missing/expired authentication returns 401, forbidden actions return 403 and unavailable scoped resources return 404. Unique constraints return 409. Uploads accept PDF/DOCX/PPTX up to 10 MiB with extension, MIME and content checks.

### Verification

Run `python -m pytest -q` from backend and `npm run build` from frontend. The backend tests use an isolated SQLite database and temporary upload directory. The production frontend build is written to frontend/dist. To serve that build, configure your web server to forward /api to Flask and serve index.html for client-side routes.

For a walkthrough, sign in as a principal to manage departments and accounts. As a department head, create a classroom and select teachers and students. As the assigned teacher, publish homework or upload a resource. As an enrolled student, download the file or open a private doubt. Return as the designated teacher to reply.
