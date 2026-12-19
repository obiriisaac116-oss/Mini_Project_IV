# AutoCare Workshop

**Car Maintenance and Repair Appointment Booking & Management System**
Group 13 &middot; 4Yr BTech IT 3 &middot; Data Management &amp; Analytics

---

## Technology stack

| Layer        | Technology                                     |
|--------------|------------------------------------------------|
| Backend      | Python 3.14, Django 5.2 LTS                    |
| Database     | PostgreSQL 17 (Docker), psycopg 3              |
| Frontend     | HTML5, CSS3, Bootstrap 5, Chart.js 4           |
| Excel export | openpyxl                                       |
| PDF export   | reportlab                                      |
| DB tool      | DBeaver (connects on port 5433)                |

---

## Project layout

```
workshop/           project package (settings split into base/dev/prod)
apps/
  accounts/         Users, Customers, authentication, role dashboards
  vehicles/         Vehicles + service-history views
  services/         Public service catalogue
  scheduling/       Appointments, appointment history, operating hours,
                    unavailable dates
  jobs/             Mechanic assignments, job cards, job updates
  quotations/       Quotations and quotation items
  inventory/        Spare parts and parts used
  billing/          Invoices and payments
  reviews/          Customer reviews and ratings
  notifications/    In-app notification system
  reports/          Dashboards, analytics, Excel / PDF exports
templates/          Shared templates (base, dashboard, role dashboards)
static/             CSS theme
```

Roles derive **only** from Django Groups (`Administrators`, `Mechanics`,
`Customers`). There is no duplicate role table.

---

## First-time setup

### 1 · Start the database container

```bash
cd ~/Desktop/Mini_Project
DBPASS=$(grep '^DB_PASSWORD=' .env | cut -d= -f2)
docker run -d --name autocare-postgres --restart unless-stopped \
  -e POSTGRES_PASSWORD="$DBPASS" \
  -p 127.0.0.1:5433:5432 \
  -v autocare_pgdata:/var/lib/postgresql/data \
  postgres:17
# Create the application role and database (once only):
docker exec autocare-postgres psql -U postgres \
  -c "CREATE ROLE workshop_user LOGIN PASSWORD '$DBPASS';"
docker exec autocare-postgres psql -U postgres \
  -c "CREATE DATABASE workshop_db OWNER workshop_user;"
# Allow test database creation:
docker exec autocare-postgres psql -U postgres \
  -c "ALTER ROLE workshop_user CREATEDB;"
```

### 2 · Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3 · Database migrations

```bash
set -a; . ./.env; set +a
python manage.py migrate
```

### 4 · Create the administrator account

```bash
python manage.py createsuperuser --noinput
# Credentials are taken from DJANGO_SUPERUSER_* in .env
```

### 5 · Load all seed data

```bash
python manage.py seed_all
```

This command is **idempotent** (safe to run multiple times). It seeds:
- Workshop operating hours (Mon–Sat, Sunday closed) and 1 holiday
- 8 services, 10 spare parts
- 4 customers, 2 mechanics, 6 vehicles
- 6 appointments at every workflow stage
- 4 job cards, quotations, parts used, 2 invoices, payments, 2 reviews

### 6 · Start the development server

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/>

---

## Everyday database commands

```bash
docker start autocare-postgres    # start after a reboot
docker stop autocare-postgres     # stop it
docker logs autocare-postgres     # inspect the server log
```

---

## Demo accounts

| Role          | Username           | Password         |
|---------------|--------------------|------------------|
| Administrator | `group13admin`     | see `.env`       |
| Mechanic 1    | `mech_james`       | `Mechanic#2026`  |
| Mechanic 2    | `mech_grace`       | `Mechanic#2026`  |
| Mechanic 3    | `mechanic_one`     | `Mech1#Fix-2026` |
| Mechanic 4    | `mechanic_two`     | `Mech2#Fix-2026` |
| Customer 1    | `alice_w`          | `Customer#2026`  |
| Customer 2    | `bob_k`            | `Customer#2026`  |
| Customer 3    | `carol_m`          | `Customer#2026`  |
| Customer 4    | `david_o`          | `Customer#2026`  |
| Customer 5    | `demo_customer`    | `Wrench#Fix-2026`|
| Customer 6    | `second_customer`  | `Second#Fix-2026`|

The administrator password is stored in `.env` as `DJANGO_SUPERUSER_PASSWORD`.

---

## Running tests

```bash
source .venv/bin/activate
set -a; . ./.env; set +a
python manage.py test apps.accounts apps.scheduling apps.jobs \
    apps.billing apps.inventory apps.reviews apps.reports
```

Expected output: **64 tests, 0 failures, 0 errors**.

---

## DBeaver connection

| Field    | Value          |
|----------|----------------|
| Host     | 127.0.0.1      |
| Port     | **5433**       |
| Database | workshop_db    |
| User     | workshop_user  |
| Password | from `.env`    |

---

## Presentation demo script

### Step 1 — Public site (no login needed)
1. Open <http://127.0.0.1:8000/>.
2. Click **Services** in the navbar — browse the catalogue anonymously.
3. Open any service detail — it shows a customer rating if reviews exist.

### Step 2 — Customer journey
1. Log in as `alice_w` / `Customer#2026`.
2. Open **My dashboard** — observe vehicle count and upcoming appointment.
3. Open **My vehicles** — click **Service history** on the Toyota Corolla
   to see the full repair record (inspection, parts, invoice, payment, review).
4. Open **My quotations** — accept or decline a quotation if one is pending.
5. Open **My invoices** — download the PDF invoice and a receipt.
6. Open **Notifications** — mark notifications read.
7. Open **My reviews** — rate a completed service.

### Step 3 — Booking flow
1. As `carol_m`, open **Book appointment**, choose the Subaru Forester,
   pick a future Monday, choose a time slot, and confirm.
2. The appointment appears with status **Pending** in My appointments.

### Step 4 — Mechanic journey
1. Log in as `mech_james` / `Mechanic#2026`.
2. Open **My jobs** — see assigned jobs at different stages.
3. Open an awaiting-inspection job and record the inspection findings.
4. Prepare a quotation with parts and labour cost.
5. Update repair progress when the customer accepts.
6. Record parts used — observe the stock count drop.

### Step 5 — Administrator dashboard
1. Log in as `group13admin`.
2. The **Reports** dashboard opens automatically — observe the
   three Chart.js charts (appointment trend, monthly revenue,
   revenue by service).
3. Click **Approve** on a pending appointment; note the history row.
4. Assign a mechanic from the job card admin page.
5. Navigate to Financial report and download the Excel file.
6. Navigate to Inventory — point out the highlighted low-stock rows.

---

## Security notes

- Passwords are hashed by Django's authentication system; plain-text
  passwords never appear in the database or source code.
- `.env` holds all secrets and is git-ignored. `.env.example` documents
  every variable.
- CSRF protection is active on every form.
- Role guards enforce access on every view through the `customer_required`,
  `mechanic_required` and `admin_required` decorators.
- PostgreSQL constraints independently enforce double-booking prevention,
  negative-stock prevention, duplicate-invoice prevention and duplicate-review
  prevention at the database level.
- Production settings (`workshop.settings.prod`) enable HTTPS-only cookies,
  HSTS, and refuse to boot with the development fallback secret key.

---

## Development stage log

| Stage | Description                                                     |
|-------|-----------------------------------------------------------------|
| 1     | Project foundation, custom user model, role groups, auth flows  |
| 2     | Service catalogue, customer vehicle management                  |
| 3     | Appointment booking, slot logic, double-booking prevention      |
| 4     | Mechanic assignments, job cards, job updates                    |
| 5     | Quotation versions, price snapshots, review flow, repair gate   |
| 6     | Parts used, transactional stock reduction                       |
| 7     | Invoices, guarded payments, PDF documents                       |
| 8     | Notifications with event hooks, customer reviews and ratings    |
| 9     | Reports, analytics, Chart.js dashboards, Excel and PDF exports  |
| 10    | Seed data, test suite (64 tests), documentation                 |
