# ExamHub — Examination Management & Slot Booking System

Flask + Jinja2 + Bootstrap 5 + SQLite. Every core flow is a plain server-rendered
form or link (full page reloads) and works with **custom JavaScript disabled**.
JavaScript is used only for the optional dashboard charts (Chart.js) and the
"Print" button on the printable scorecard.

## Setup

```bash
cd exam_management
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                      # or: flask --app app run
```

Open <http://127.0.0.1:5000>. Bootstrap and Chart.js are vendored in
`app/static/vendor/`, so the UI works offline.

### Default admin

There is **no admin registration route**. On first start an admin is seeded
(only if no admin exists):

| username | password |
|----------|----------|
| `admin`  | `Admin@123` |

Change it **before the first run** with environment variables
`ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` (e.g. `ADMIN_PASSWORD='S3cret!pass' python app.py`).
If the admin already exists, change the password by deleting `instance/exam_management.db`
(development) or updating the `users` row. Also set `SECRET_KEY` in production.

### How the database is created

`create_app()` calls `db.create_all()` on every start, so the SQLite file
`instance/exam_management.db` is created from scratch when missing (no `.db`
file is shipped). SQLite foreign keys are enforced through a
`PRAGMA foreign_keys=ON` connect listener. The URI can be changed with
`EXAM_DATABASE_URI` (SQLite only; a generic `DATABASE_URL` is intentionally ignored).

### Demo data (optional, never automatic)

```bash
python seed.py            # add demo data
python seed.py --reset    # DROP everything and re-create (destructive)
```
Creates 3 courses, 4 exams (Draft / Slot Creation / Booking Open / Completed),
rubrics, 3 approved examiners + 1 pending, 10 students, slots, bookings and
evaluations. Demo users: `student1`…`student10`, `examiner1`…`examiner3`,
`examiner_pending` — password `Passw0rd!`.

### Tests

```bash
python -m pytest -q        # in-memory SQLite, ~40 tests
```

## Project structure

```
exam_management/
├── app.py              entry point (create_app + run)
├── config.py           Config / TestConfig
├── seed.py             optional demo data
├── requirements.txt    pinned versions
├── DEMO_SCRIPT.md      step-by-step walkthrough
├── app/
│   ├── __init__.py     application factory, admin seed, error handlers
│   ├── extensions.py   db, login_manager, csrf
│   ├── models.py       all SQLAlchemy models + constraints
│   ├── services.py     ALL business rules (booking, slots, evaluation, admin tools)
│   ├── utils.py        window checks, effective_status, pagination, scorecard PDF
│   ├── decorators.py   role_required, approved_examiner_required
│   ├── forms.py        Flask-WTF forms
│   ├── notifications.py  console/file e-mail fallback (instance/outbox.log)
│   ├── clock.py        single source of "now" (patched in tests)
│   ├── blueprints/     auth, admin, examiner, student, api
│   ├── templates/      Jinja2 (auth/, admin/, examiner/, student/, errors/)
│   └── static/         vendor/ (Bootstrap, Chart.js), css/, js/charts.js
└── tests/              pytest suite
```

## Feature → requirement mapping

| Requirement | Where |
|---|---|
| Admin dashboard counts (+ pending approvals, charts) | `blueprints/admin.py::dashboard`, `admin/dashboard.html` |
| Course / exam / rubric CRUD, timeline editor | `admin.py` courses/exams/rubrics, `forms.ExamForm`, `services.timeline_errors/rubric_errors` |
| Examiner add / approve / reject / deactivate / reactivate | `admin.py::examiner_*`, `services.examiner_action` |
| Assign examiners (many-to-many) | `admin.py::exam_assign`, `services.set_assignments` |
| Open/close slot creation & booking | `admin.py::exam_toggle`, `services.toggle_*`, status buttons `exam_status` |
| All slots / bookings / students / history, filters | `admin.py` slots, bookings, students, audit |
| Global search by name or ID | `admin.py::search` |
| Reschedule booking, change examiner, reassign slots | `services.reschedule_booking`, `change_slot_examiner`, `reassign_upcoming_slots` |
| Publish / unpublish results | `services.publish_results` |
| Examiner register → pending gate → dashboard | `auth.py`, `decorators.approved_examiner_required`, `examiner/pending.html` |
| Slot CRUD with window, overlap, lock rules | `services.create_slot/update_slot/delete_slot` |
| Evaluate own students with rubric | `examiner.py::evaluate`, `services.save_evaluation` |
| Student browse/search/filter, book, cancel, history | `student.py`, `services.book_slot/cancel_booking` |
| Results, per-criterion marks, remarks, scorecard (PDF + print) | `student.py::results/result_detail/scorecard*` |
| REST/JSON API (bonus) | `blueprints/api.py` (`/api/v1/...`) |
| Charts, CSV export, e-mail fallback (bonus) | dashboard, `admin.export_csv`, `notifications.py` |

## Business-rule summary

* **Slot creation**: examiner must be assigned, the exam's slot-creation toggle must be open, and
  `slot_creation_start <= now <= slot_creation_end`. Slots must start in the future, last at least
  the exam duration, and may not overlap another slot of the same examiner.
* **Slot edit/delete lock**: examiners may change a slot only before `booking_start` and while it has
  no active bookings; afterwards only the admin can. Slots with booking history are cancelled, not deleted.
* **Booking**: exam booking toggle open **and** inside the booking window; slot `Available`, in the future,
  examiner approved. Seats are taken with an atomic
  `UPDATE … SET available_seats = available_seats - 1 WHERE id=? AND available_seats > 0` (rowcount must be 1).
  A partial unique index `(student_id, examination_id) WHERE status != 'Cancelled'` plus a code check
  prevent duplicate bookings; overlapping time ranges across exams are also rejected.
* **Auto-close/reopen**: slot becomes `Full` at 0 seats and `Available` again when a seat frees
  (unless Cancelled/Completed).
* **Cancellation**: only `Booked` bookings and only until the exam's `booking_end`; the row is kept with
  status `Cancelled`. Rebooking afterwards is allowed.
* **Evaluation**: only by the slot's examiner (403 otherwise), only after the slot start time
  (`EVALUATION_ALLOWED_FROM=date` switches to the slot date), only for non-cancelled bookings, editable until
  results are published. Each criterion is validated `0..max`.
  **Scaling formula**: `total = Σ criterion marks` if the rubric total equals the exam maximum, otherwise
  `total = Σ criterion marks ÷ rubric total × exam max marks` (rounded to 2 decimals); shown in the UI.
* **Results visibility**: students see marks/remarks only after the admin publishes the exam's results.
* **Admin reschedule**: same exam, target `Available` with seats, no student overlap; both seat counters are
  updated atomically; booking id is preserved; evaluated bookings need an explicit confirmation tick.
* **Change examiner**: new examiner must be Approved, assigned to the exam and free; blocked if any
  evaluation was submitted for the slot; everything is written to the audit log.
* **Deactivated examiners** lose dashboard access; their upcoming slots with bookings are flagged on the
  admin dashboard / examiner page for reassignment.
* **Status workflow**: Draft → Slot Creation → Booking Open → Closed → Completed (advance/rewind buttons keep the
  two manual toggles consistent). An action needs the toggle/status **and** the date window; `effective_status()`
  combines both for display.
* **Deletes**: courses/exams/slots are hard-deleted only when nothing depends on them, otherwise deactivated/closed/cancelled.

## Security notes

CSRF tokens on every POST form (Flask-WTF `CSRFProtect`), state changes only via POST (GET shows a confirmation
page), Werkzeug password hashing, password rules (≥ 8 chars, letter + digit), safe `next` redirects, role decorators
on every protected route, ownership checks on every object access, ORM-only queries, Jinja autoescape on.

## Assumptions

* All datetimes are stored as **naive local server time** (single time-zone deployment); formatted by the `dt` Jinja filter.
* Examiners and students are not deleted; admin deactivation of an examiner is by status (`Deactivated`) and
  the user can still log in but only sees the status page.
* A booking's `student_id` references `student_profile.id`, a slot's `examiner_id` references `examiner_profile.id`.
* Students see exams in any non-Draft state belonging to an active course.
* Slots whose evaluations are all submitted become `Completed` automatically.
* E-mail notifications are written to the console log and `instance/outbox.log` (no SMTP, Flask-Mail not used).
* Navbar uses non-collapsing, wrapping layout so it works without Bootstrap JS.

## Known limitations

* No password-reset flow and no e-mail verification.
* SQLite serialises writes; the atomic seat update protects correctness, not throughput.
* No admin UI to manage admin accounts or disable individual student accounts.
* Rubric criteria that already have awarded marks cannot be edited or deleted.
* The optional JSON API is read-only and uses the session login (no tokens).
