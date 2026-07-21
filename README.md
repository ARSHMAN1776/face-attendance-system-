# FaceAtten — Attendance System Using Facial Recognition

A production-oriented **Django** web application that automates workforce attendance using **facial recognition**. Employees mark their **Time-In** and **Time-Out** simply by looking at a camera — no cards, no fingerprints, no manual registers. Administrators register employees, capture face data, train the recognition model, manage leave, grant emergency overrides, and view rich analytics dashboards.

The system is designed as an efficient, secure replacement for traditional manual attendance in corporate offices, schools, and organizations.

---

## Table of Contents

- [Key Features](#key-features)
- [How the Face Recognition Works](#how-the-face-recognition-works)
- [Security Features](#security-features)
- [User Roles](#user-roles)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Data Models](#data-models)
- [Screens & Pages](#screens--pages)
- [Getting Started](#getting-started)
- [Default User Accounts](#default-user-accounts)
- [API Endpoints](#api-endpoints)
- [Configuration](#configuration)
- [Development](#development)
- [Documentation](#documentation)
- [Credits](#credits)

---

## Key Features

### Attendance
- **Browser-based Face ID scanning** — mark Time-In / Time-Out from any webcam directly in the browser (Apple Face ID–style UI).
- **Blink liveness detection** — the system requires a live blink (eye open → closed) before accepting a scan.
- **Anti-spoofing** — a Laplacian-variance texture check rejects flat/blurred images such as photos on a phone screen.
- **One Time-In / One Time-Out per day**, with **admin-granted emergency overrides** for exceptional cases.
- **Break-time tracking** — multiple in/out pairs in a day are validated and break hours computed automatically.

### Employee Management
- Register new employees (admin only).
- Capture face data in the browser — **5 face embeddings** encoded instantly (no raw images stored).
- **Background model training** with a live progress bar; **auto-training** kicks off automatically once capture completes.

### Leave Management
- Employees apply for **single-day or multi-day leave** with a reason.
- Admins **approve / reject** requests with comments.
- Approved leave days are excluded from absence penalties and **preserve attendance streaks**.

### Analytics & Reporting
- **Admin dashboard** — live KPIs (total employees, present today, absent, attendance rate), recent-activity feed, and top performers.
- **Employee dashboard** — personal monthly stats, attendance streak, hours this week, last scan.
- Reports by **date**, by **employee** (date range), and by **month**, plus employee **self-service** monthly performance.
- **Interactive charts** (Chart.js) — weekly trends, hours-per-employee, attendance-rate donuts — plus server-rendered Matplotlib/Seaborn graphs and a **t-SNE** visualization of the trained face embeddings.

---

## How the Face Recognition Works

| Stage | Technology |
| :--- | :--- |
| **Face Detection** | Dlib HOG frontal face detector |
| **Facial Landmarks** | Dlib 68-point shape predictor (for face alignment) |
| **Face Embeddings** | `face_recognition` (Adam Geitgey) — 128-dimensional vectors |
| **Recognition** | Direct **embedding-distance matching** (L2), Face ID–style — plus a linear **SVM** (scikit-learn) model for classification |

The modern browser flow encodes each captured frame into a 128-dim embedding on the spot and stores only the vector — **raw face images are never persisted**. Recognition then compares an incoming face against stored embeddings using a per-person top-K average distance with a strict threshold and an ambiguity margin, so lookalikes and fluky matches are rejected.

A legacy OpenCV desktop-window capture path (300 images + SVM training) is also supported for backward compatibility.

---

## Security Features

- **Encryption at rest** — every stored face embedding is encrypted with **AES-256 (Fernet)**. The key is derived from Django's `SECRET_KEY`, so biometric data is unreadable without the server key. Legacy plain-NumPy files are still readable for seamless migration.
- **Liveness + anti-spoofing** — blink detection (Eye Aspect Ratio) and texture-blur analysis prevent photo/video replay attacks.
- **Identity binding** — non-admin users can only mark their **own** attendance; another recognized face is explicitly denied.
- **Role-based access control** — admin-only views redirect unauthorized users.
- **Environment-based secrets** — `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` are configurable via environment variables for production.

---

## User Roles

### Admin
- Login
- Register new employees
- Capture employee face photos & train the model
- Grant / revoke **emergency attendance overrides**
- Approve / reject **leave requests**
- View attendance reports for all employees (by date, employee, or month)

### Employee
- Login
- Mark Time-In / Time-Out via face scan
- Apply for leave
- View personal attendance reports and monthly performance

---

## Tech Stack

- **Backend:** Python, Django 3.1
- **Face Recognition:** dlib, face-recognition, OpenCV, imutils
- **ML / Data:** scikit-learn (SVM, t-SNE), NumPy, pandas, django-pandas
- **Visualization:** Matplotlib, Seaborn (server-side), Chart.js (client-side)
- **Security:** cryptography (Fernet / AES-256)
- **Frontend:** Django Templates, Bootstrap 4 + crispy-forms, custom glassmorphic dark theme, vanilla JS + WebRTC `getUserMedia`
- **Database:** SQLite (default)

---

## Project Structure

```
attendance software/
├── Attendance-System-Using-Face-Recognition/   # Django project root
│   ├── attendance_system_facial_recognition/    # settings, urls, wsgi
│   ├── recognition/                             # core app: attendance, scanning, reports
│   │   ├── views.py                             # all attendance/recognition logic + face API
│   │   ├── forms.py                             # date/username/month/leave forms
│   │   ├── templates/recognition/               # dashboards, reports, scanning UI
│   │   └── static/recognition/                  # CSS + generated graphs
│   ├── users/                                   # auth app: models, register, login
│   │   ├── models.py                            # Present, Time, AttendanceOverride, LeaveRequest
│   │   └── templates/users/login.html
│   ├── face_recognition_data/                   # embeddings (.npy), svc.sav, classes.npy
│   ├── manage.py
│   └── requirements.txt
├── Documentation/                               # SRS, project report, UML designs
├── scripts/                                     # helper/maintenance scripts
├── requirements-dev.txt                         # linting, testing, pre-commit tools
└── README.md
```

---

## Data Models

| Model | Purpose | Key Fields |
| :--- | :--- | :--- |
| **Present** | One record per employee per day marking presence | `user`, `date`, `present` (unique per user+date) |
| **Time** | Every Time-In / Time-Out event | `user`, `date`, `time`, `out` (bool) |
| **AttendanceOverride** | Admin-granted one-time emergency access | `user`, `date`, `granted_by`, `used`, `used_at` |
| **LeaveRequest** | Employee leave applications | `user`, `start_date`, `end_date`, `reason`, `status`, `actioned_by`, `comment` |

---

## Screens & Pages

- **Home** — marketing landing page with feature highlights and a biometric demo.
- **Login** — split-panel biometric-themed login with show/hide password.
- **Admin Dashboard** — KPI cards, quick actions, Face ID quick-scan, recent activity.
- **Employee Dashboard** — welcome banner, personal stats, monthly bar, time-in/out actions.
- **Add Face Photos** — in-browser capture wizard with live face-detection indicator, progress ring, and auto-training status.
- **Grant Override** — admin grants/revokes emergency attendance access.
- **Apply Leave / View Leave Requests** — leave application and admin approval workflow.
- **Attendance Reports** — by date, by employee, by month, and employee self-service monthly performance, with Chart.js visualizations.
- **Not Authorised** — access-denied page.

The UI is a cohesive **dark, glassmorphic theme** (Inter font, indigo/cyan accents, animated scan rings) with responsive cards and semantic status badges.

---

## Getting Started

### 1. Prerequisites
- **Python 3.8+** (the repo has been run on 3.13).
- A working **webcam**.
- Download the required **facial recognition data file** and place it inside
  `Attendance-System-Using-Face-Recognition/face_recognition_data/`:
  [Download here](https://drive.google.com/uc?export=download&id=1HzO-rnEqgkZ6tLt48yWhYgHk1_zOIYhf)

> **Note on dlib:** Installing `dlib` may require CMake and a C++ build toolchain. On Windows, installing a prebuilt `dlib` wheel matching your Python version is the easiest route.

### 2. Create & activate a virtual environment
```cmd
cd "attendance software"
python -m venv .venv
```
- **PowerShell:** `.\.venv\Scripts\Activate.ps1`
- **CMD:** `.venv\Scripts\activate.bat`

Once active, your prompt shows `(.venv)`.

### 3. Install dependencies
```cmd
cd Attendance-System-Using-Face-Recognition
pip install -r requirements.txt
```

### 4. Apply migrations (if starting from a fresh database)
```cmd
python manage.py migrate
```

### 5. Run the development server
```cmd
python manage.py runserver
```

### 6. Open the app
- **http://127.0.0.1:8000/** or **http://localhost:8000/**

---

## Default User Accounts

The bundled database ships with these accounts. For convenience each **password matches the username**.

| Username | Role | Password |
| :--- | :--- | :--- |
| `admin` | Admin / Superuser | `admin` |
| `Arshman12` | Employee | `Arshman12` |
| `usama11` | Employee | `usama11` |
| `abdullah123` | Employee | `abdullah123` |
| `aliadan11` | Employee | `aliadan11` |
| `rauf12` | Employee | `rauf12` |

> Change these credentials before any real deployment.

---

## API Endpoints

Browser-based face capture and scanning use JSON endpoints:

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/capture_frame/` | POST | Encode a captured frame into an embedding (admin only) |
| `/api/scan_attendance/` | POST | Recognize a face + liveness check and mark attendance |
| `/api/delete_face_data/` | POST | Clear stored embeddings for a user (admin only) |
| `/api/train_status/` | GET | Poll background training progress |

---

## Configuration

Set these environment variables for production:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | insecure dev key | **Also the biometric encryption key** — set and keep stable |
| `DJANGO_DEBUG` | `True` | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated allowed hosts |
| `DB_ENGINE` | _(unset → SQLite)_ | Set to `postgresql` to use PostgreSQL |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | — | PostgreSQL connection details |

Settings are loaded from a `.env` file automatically (see [`.env.example`](Attendance-System-Using-Face-Recognition/.env.example)). Copy it to `.env` and fill in your values.

When `DJANGO_DEBUG=False`, production security (HTTPS redirect, secure cookies, HSTS, XSS/clickjacking protection) is enabled automatically.

> ⚠️ Because embeddings are encrypted with a key derived from `SECRET_KEY`, changing the key will make previously stored face data undecryptable. Keep it consistent, or re-capture faces after a key change.

---

## Deployment

For hosting on a real production server (PostgreSQL, Gunicorn, HTTPS), see the full **[Deployment Guide](Attendance-System-Using-Face-Recognition/DEPLOYMENT.md)**. Install production dependencies with:

```cmd
pip install -r requirements.txt -r requirements-prod.txt
```

---

## Development

Developer tooling lives in `requirements-dev.txt`:

```cmd
pip install -r requirements-dev.txt
pre-commit install
```

Includes **black**, **isort**, **flake8**, **mypy**, **bandit** (security), and **pytest / pytest-django**.

The project ships with a test suite (`recognition/tests.py`) covering access control, model integrity, the leave workflow, and helper functions. Run it with:
```cmd
python manage.py test
```

Helper scripts in `scripts/`:
- `setup_env.ps1` — create the venv and install all dependencies.
- `list_images.py` / `list_images_all.py` — inventory image files in the repo.
- `delete_images.py` — clean generated/graph images.
- `write_templates.py` — regenerate HTML templates.

---

## Documentation

The [`Documentation/`](Documentation) folder contains the full **SRS**, **Project Report** (PDF & DOCX), and **UML diagrams**.

---

## Credits

**Developed by:** Arshman Rasool

Built on the open-source face-recognition stack by **Adam Geitgey** (`face_recognition`) and **Davis King** (`dlib`).
