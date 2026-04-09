# 🔧 Smart College Maintenance Management System

> A production-grade, full-stack web application for managing campus maintenance operations — with AI-powered complaint prioritization, role-based access control, real-time dashboards, and staff performance analytics.

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Database Design](#-database-design)
- [Quick Start](#-quick-start)
- [User Roles & Access](#-user-roles--access)
- [AI Priority Engine](#-ai-priority-engine)
- [Demo Credentials](#-demo-credentials)
- [Screenshots Guide](#-screenshots-guide)
- [API Endpoints](#-api-endpoints)
- [Troubleshooting](#-troubleshooting)

---

## 🎯 Project Overview

The **Smart College Maintenance Management System (Smart CMS)** solves the core operational problems faced by college campuses:

| Problem | Our Solution |
|---|---|
| Complaints not tracked | Unique complaint IDs with full history |
| Delays in resolution | Auto delay detection + threshold alerts |
| No staff accountability | Staff assignment + performance dashboard |
| No priority handling | AI keyword engine assigns HIGH/MEDIUM/LOW |
| No analytics | Charts, reports, and CSV export |

---

## ✨ Features

### 🔐 Authentication & Role Control
- Custom `AbstractBaseUser` model with 3 roles: Admin, Student, Staff
- Staff accounts start **inactive** — require admin approval before login
- Secure password hashing via Django's built-in PBKDF2

### 🤖 AI Priority Engine
- Analyzes complaint description text in real time
- Auto-assigns `HIGH`, `MEDIUM`, or `LOW` priority
- Live preview as user types (via AJAX)
- Admin can override AI decision at any time

### 📋 Complaint Management
- Unique complaint IDs (format: `CMP202401XXXX`)
- 7 complaint types: Electrical, Plumbing, Furniture, IT, Cleaning, Civil, Other
- Image attachment support
- Full status workflow: `Pending → In Progress → Completed / Delayed`

### 📊 Dashboards
- **Admin**: Stats cards, bar/doughnut charts, recent complaints, staff performance
- **Student**: My complaints, status overview, recent activity
- **Staff**: Assigned tasks, high-priority alerts, completion rate

### 🔔 Notifications
- In-app alerts for status changes, assignments, completions
- Unread badge in sidebar + navbar
- Auto-marked as read when page is visited

### 📈 Analytics & Reports
- Monthly trend line chart
- Complaint type frequency bar chart
- Staff efficiency ranking table with progress bars
- CSV export of all complaints

### ⏰ Delay Detection
- Auto-detects overdue complaints on each dashboard load
- Threshold varies by type + priority (e.g., Electrical+HIGH = 4 hours)
- Visual "OVERDUE" badge on complaint cards

### ⭐ Feedback & Ratings
- Students rate resolved complaints 1–5 stars
- Written comments supported
- Logged in activity timeline

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.10+ · Django 4.2 |
| **Database** | SQLite (dev) — swap to PostgreSQL for production |
| **Frontend** | HTML5 · CSS3 (custom design system) · Vanilla JS |
| **Charts** | Chart.js 4.4 (CDN) |
| **Icons** | Font Awesome 6.5 (CDN) |
| **Fonts** | Plus Jakarta Sans · JetBrains Mono (Google Fonts) |
| **File Upload** | Django + Pillow |

---

## 📁 Project Structure

```
smart_cms/
├── manage.py
├── requirements.txt
├── README.md
├── database/
│   └── db.sqlite3              # Created on first migrate
├── media/
│   └── complaints/             # Uploaded complaint images
├── college_maintenance/        # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── core/                       # Main application
    ├── models.py               # User, Complaint, Assignment, Log, Feedback, Notification
    ├── views.py                # All views with role-based access
    ├── forms.py                # All Django forms
    ├── urls.py                 # URL routing
    ├── utils.py                # AI engine, helpers, stat calculators
    ├── admin.py                # Django admin registration
    ├── apps.py
    ├── context_processors.py  # Global template variables
    ├── migrations/
    ├── management/
    │   └── commands/
    │       └── seed_data.py    # Demo data seeder
    ├── static/core/
    │   ├── css/main.css        # Full design system (~800 lines)
    │   └── js/main.js          # UI interactions, AI preview, charts
    └── templates/core/
        ├── base.html           # Sidebar layout template
        ├── landing.html        # Public landing page
        ├── login.html          # Login page
        ├── register.html       # Registration form (student/staff)
        ├── register_choice.html
        ├── dashboard_admin.html
        ├── dashboard_student.html
        ├── dashboard_staff.html
        ├── raise_complaint.html
        ├── complaint_list.html
        ├── complaint_detail.html
        ├── assign_complaint.html
        ├── admin_users.html
        ├── analytics.html
        └── notifications.html
```

---

## 🗃️ Database Design

### Normalized Schema (5 Tables)

```
┌─────────────────────────────────────┐
│              USERS                  │
│  user_id (PK)                       │
│  name, email (UNIQUE)               │
│  password (hashed)                  │
│  role: admin | student | staff      │
│  status: active | inactive          │
│  department, phone, created_at      │
└──────────────┬──────────────────────┘
               │1
               │∞
┌──────────────▼──────────────────────┐
│           COMPLAINTS                │
│  complaint_id (PK, auto CMP...)     │
│  user_id (FK → users)               │
│  complaint_type, description        │
│  building, floor, room              │
│  priority: high | medium | low      │
│  status: pending | in_progress...   │
│  image, created_at, resolved_at     │
└────┬───────────────────┬────────────┘
     │1                  │1
     │∞                  │∞
┌────▼──────┐    ┌───────▼──────────────┐
│ASSIGNMENTS│    │    ACTIVITY_LOGS     │
│ id (PK)   │    │  log_id (PK)         │
│complaint  │    │  complaint_id (FK)   │
│staff_id   │    │  performed_by (FK)   │
│assigned_by│    │  action, description │
│assigned_at│    │  timestamp           │
│is_active  │    └──────────────────────┘
│notes      │
└───────────┘
     │1
     │
┌────▼──────────────────┐    ┌────────────────────────┐
│       FEEDBACK        │    │     NOTIFICATIONS      │
│  feedback_id (PK)     │    │  id (PK)               │
│  complaint_id (FK,1-1)│    │  user_id (FK)          │
│  submitted_by (FK)    │    │  title, message        │
│  rating (1-5)         │    │  notification_type     │
│  comment              │    │  is_read, complaint_fk │
│  submitted_at         │    │  created_at            │
└───────────────────────┘    └────────────────────────┘
```

**Normalization:** All tables are in 3NF — no transitive dependencies, proper foreign key constraints, no data redundancy.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)

### Step 1 — Clone / Extract Project
```bash
cd smart_cms
```

### Step 2 — Create Virtual Environment
```bash
# Create
python -m venv venv

# Activate (Linux/Mac)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### Step 3 — Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Apply Database Migrations
```bash
python manage.py makemigrations core
python manage.py migrate
```

### Step 5 — Seed Demo Data
```bash
python manage.py seed_data
```
This creates:
- 1 Admin account
- 5 Student accounts
- 4 Active Staff accounts + 1 Pending staff
- 15 realistic complaints with assignments, logs, notifications

### Step 6 — Run the Development Server
```bash
python manage.py runserver
```

### Step 7 — Open in Browser
```
http://127.0.0.1:8000/
```

---

## 👥 User Roles & Access

### 🔴 Admin
| Action | Access |
|---|---|
| View all complaints | ✅ |
| Assign staff to complaints | ✅ |
| Override AI priority | ✅ |
| Approve / deactivate staff | ✅ |
| View analytics dashboard | ✅ |
| Export CSV reports | ✅ |

**Login:** `admin@college.edu` / `Admin@1234`

### 🔵 Student
| Action | Access |
|---|---|
| Register (instant access) | ✅ |
| Raise complaints | ✅ |
| View own complaint history | ✅ |
| Track status in real time | ✅ |
| Submit feedback & ratings | ✅ |

**Login:** `student1@college.edu` / `Student@1234`

### 🟢 Staff
| Action | Access |
|---|---|
| Register (needs admin approval) | ✅ |
| Login after approval | ✅ |
| View assigned complaints only | ✅ |
| Update status (In Progress/Complete) | ✅ |
| Add work remarks | ✅ |

**Login:** `staff1@college.edu` / `Staff@1234`

---

## 🧠 AI Priority Engine

Located in `core/utils.py` — the `ai_predict_priority()` function:

```python
# HIGH priority triggers (immediate danger)
"fire", "spark", "flame", "smoke", "shock", "electrocution",
"leak", "flooding", "pipe burst", "short circuit", "gas leak",
"dangerous", "hazardous", "emergency", "urgent", "critical", "collapse"

# MEDIUM priority triggers (functional issues)
"not working", "damaged", "broken", "faulty", "malfunction",
"failure", "defective", "jammed", "no power", "no water", "no signal"

# LOW priority (everything else)
Default classification for routine maintenance requests
```

### How it Works:
1. User types complaint description
2. JavaScript calls `/api/ai-priority/` via AJAX (debounced 600ms)
3. Python regex matches against keyword patterns
4. Returns `{ priority, confidence, matched_keywords, reason }`
5. Live preview appears below the text area

### Admin Override:
Admins can change AI-assigned priority at any time from the complaint detail page. Overridden complaints are flagged with a `✏️` icon.

---

## 🔑 Demo Credentials

| Role | Email | Password |
|---|---|---|
| Admin | admin@college.edu | Admin@1234 |
| Student 1 | student1@college.edu | Student@1234 |
| Student 2 | student2@college.edu | Student@1234 |
| Staff (Electrical) | staff1@college.edu | Staff@1234 |
| Staff (Plumbing) | staff2@college.edu | Staff@1234 |
| Staff (IT) | staff3@college.edu | Staff@1234 |
| Staff Pending | staff_pending@college.edu | Staff@1234 |

---

## 🔗 API Endpoints

| Method | URL | Description | Auth |
|---|---|---|---|
| GET | `/` | Landing page | Public |
| GET/POST | `/login/` | Login | Public |
| GET/POST | `/register/student/` | Student registration | Public |
| GET/POST | `/register/staff/` | Staff registration | Public |
| GET | `/dashboard/` | Role-based dashboard | Login required |
| GET | `/complaints/` | Complaint list (filtered) | Login required |
| GET/POST | `/complaints/raise/` | Submit new complaint | Student/Admin |
| GET | `/complaints/<id>/` | Complaint detail | Role-based |
| POST | `/admin/complaints/<id>/assign/` | Assign to staff | Admin only |
| POST | `/admin/complaints/<id>/update/` | Update priority/status | Admin only |
| GET | `/admin/users/` | User management | Admin only |
| POST | `/admin/users/<id>/approve/` | Approve staff | Admin only |
| POST | `/admin/users/<id>/toggle/` | Toggle user status | Admin only |
| GET | `/admin/analytics/` | Analytics page | Admin only |
| GET | `/admin/export/csv/` | Download CSV report | Admin only |
| GET | `/notifications/` | All notifications | Login required |
| GET | `/api/ai-priority/` | AI priority AJAX | Login required |
| GET | `/api/unread-count/` | Notification count | Login required |

---

## 🎨 Design System

The UI uses a custom CSS design system (`core/static/core/css/main.css`):

- **Primary Color**: Indigo `#4f46e5`
- **Success**: Emerald `#10b981`
- **Warning**: Amber `#f59e0b`
- **Danger**: Red `#ef4444`
- **Typography**: Plus Jakarta Sans (UI) + JetBrains Mono (IDs/timestamps)
- **Sidebar**: Deep indigo gradient with frosted-glass effect
- **Cards**: White with subtle shadows and hover lift
- **Fully responsive**: Sidebar collapses to overlay on mobile

---

## 🐛 Troubleshooting

### `No module named 'django'`
```bash
# Activate your virtual environment first
source venv/bin/activate
pip install -r requirements.txt
```

### `Table does not exist` / DB errors
```bash
python manage.py makemigrations core
python manage.py migrate
```

### Images not showing after upload
Make sure `MEDIA_ROOT` directory exists:
```bash
mkdir -p media/complaints
```

### Staff login not working
Staff accounts are inactive by default. Log in as **admin** and go to `Admin → Manage Users` to approve the account.

### Port already in use
```bash
python manage.py runserver 8080
# Then open http://127.0.0.1:8080/
```

### Reset the database and re-seed
```bash
rm database/db.sqlite3
python manage.py migrate
python manage.py seed_data
```

---

## 🏗️ Production Deployment Notes

For production deployment, change the following in `settings.py`:

```python
DEBUG = False
SECRET_KEY = 'your-randomly-generated-secret-key'
ALLOWED_HOSTS = ['yourdomain.com']

# Use PostgreSQL
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'smart_cms_db',
        'USER': 'your_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

Install additional packages:
```bash
pip install psycopg2-binary gunicorn whitenoise
```

---

## 📜 License

This project is developed for academic/DBMS project purposes.

---

*Built with ❤️ using Python Django — Smart College Maintenance Management System*
