Project-specific Copilot / AI agent instructions
===============================================

Target repo: Blood Bank Management (single-file Flask app).

Keep responses concise and make minimal, focused edits. This repo is small and uses a single `app.py` containing the Flask app, SQLAlchemy models, and inline HTML templates.

Key files & locations
- `app.py` — single place for models (Donor, Donation, BloodUnit, BloodRequest), routes, and the inline `BASE_HTML` template.
- `instance/bloodbank.db` — SQLite database file created at runtime.
- `static/uploads/` — stored donor photos. Add new static assets (JS/CSS) here under `static/`.
- `README.txt` — project README and quick-start commands.

Big-picture architecture notes
- This is a monolithic Flask app (no blueprints yet). Prefer introducing small, well-named blueprints when adding features (e.g., `auth`, `members`, `reports`, `payments`).
- SQLAlchemy models live in `app.py`. When adding complexity, extract `models.py` and a `services/` layer (e.g., `services/report_service.py`, `services/auth_service.py`).
- Templates are rendered via `render_template_string()` using the `BASE_HTML` string. Prefer migrating to `templates/` directory for larger UI work.

Project conventions & patterns (important for an AI agent)
- Language/locale: UI uses Arabic (rtl). Keep direction (`dir="rtl"`) and Bootstrap RTL CSS when editing UI.
- Small deployments: DB is a local SQLite at `instance/bloodbank.db`. Avoid hardcoding production secrets in `app.py` (app uses `SECRET_KEY = 'dev-secret'`).
- File uploads: photos saved to `static/uploads/` using a timestamped filename. Reuse `UPLOAD_FOLDER` and `ALLOWED_EXT` constants.
- Date handling: models use `datetime`/`date` and custom helpers `calculate_age()` and `check_eligibility()`. Use these helpers instead of reimplementing logic.

Where to add the requested features (practical pointers)
- RBAC / JWT: Add a new `auth` blueprint and a `services/auth_service.py`. Use `flask_jwt_extended` and create a decorator/middleware that checks `current_user.role` (roles: `admin`, `trainer`). Protect routes by role.
  Example route guard pattern (place in `auth` or `decorators`):
  - Attach `role` claim in JWT on login. Check with a small function `require_role('trainer')` that aborts with 403.

- Reports & PDFs: Add a `reports` blueprint and `services/report_service.py`. For PDF generation on the backend use a stable library such as `WeasyPrint` or `reportlab` (WeasyPrint is easier for HTML->PDF). Generate a PDF and stream it with correct headers for download.
  - Store/serve PDFs from `static/reports/` or stream directly.

- QR check-in: Create `Member.qr_code` field (or a separate `QRCode` model). For generation use the Python `qrcode` library or `segno`, store PNGs under `static/qr/`. For scanning, add a frontend page under `static/js/qr_scan.html` that uses a camera scanner (e.g., `html5-qrcode` or `instascan`). When the scanner reads a member ID, POST to `/attendance/checkin` which marks attendance.

- Payments & receipts: Add a `payments` blueprint and `services/payment_service.py`. After payment success generate a PDF receipt using the same PDF library and return a download link. Receipt fields: gym (project) name, member name, plan, amount, date, expiry.

- Notifications & dashboard: Add a `dashboard` blueprint and a small `cron`-like check (on each dashboard load or via a scheduled job) that flags subscriptions expiring within 3 days. UI: add a red row class for expired members and an alert card for upcoming expirations.

Developer workflows & commands (discovered from README.txt)
- Create and activate venv (Windows):
  python -m venv venv
  venv\Scripts\activate
- Install deps:
  python -m pip install flask flask_sqlalchemy
- Run locally:
  python app.py
- DB reset: delete `instance/bloodbank.db` and restart app (it recreates tables).

Safety and security notes
- Do NOT commit production secrets into `app.py`. Use environment variables and `python-dotenv` when adding config.
- For JWT tokens store only non-sensitive claims and validate roles server-side.

When changing the project structure
- Prefer additive changes (create `services/`, `blueprints/`, `templates/`) rather than large rewrites of `app.py` in one PR. Split into small PRs: (1) extract models, (2) add auth, (3) add reports, (4) add QR attendance.

Examples from this codebase to reference
- Models: `Donor`, `Donation`, `BloodUnit`, `BloodRequest` in `app.py` — keep naming and common fields consistent when adding new models (e.g., `Member` same fields as `Donor` if reusing semantics).
- Uploads: `UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')` — reuse this pattern for reported PDFs (`static/reports/`) and QR images (`static/qr/`).

If you need to make non-trivial changes
- Create a short PR and include tests or a quick manual test plan in the PR description (how to create a user, how to generate QR and test scanner).

If anything here is unclear, or you want me to implement one of the requested feature groups now (e.g., RBAC + auth routes), tell me which subset to implement first and I will create the minimal files and run a quick local test.

-- End of instructions
