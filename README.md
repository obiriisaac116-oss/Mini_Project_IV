# AutoCare Workshop

Car Maintenance and Repair Appointment Booking & Management System.

Group 13 &middot; 4Yr BTech IT 3 &middot; Data Management & Analytics.

## Stack

- **Backend:** Python 3.14 + Django 5.2 LTS (custom User model, Groups and Permissions)
- **Database:** PostgreSQL (psycopg 3 driver), inspected with DBeaver
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Exports:** openpyxl (Excel), reportlab (PDF)

## Project layout

```
workshop/          project package (settings split into base/dev/prod, root urls)
apps/
  accounts/        Users, Customers, authentication, role dashboards
  vehicles/        Vehicles + service-history views
  services/        Services catalogue
  scheduling/      Appointments, appointment history, operating hours, unavailable dates
  jobs/            Mechanic assignments, job cards, job updates
  quotations/      Quotations and quotation items
  inventory/       Spare parts and parts used
  billing/         Invoices and payments
  reviews/         Reviews and ratings
  notifications/   In-app notifications
  reports/         Dashboards, analytics, Excel/PDF exports
templates/         shared templates
static/            stylesheets and other static files
```

Roles come only from Django Groups (`Administrators`, `Mechanics`,
`Customers`); there is no duplicate role table.

## Local setup (Arch Linux)

One-time system preparation:

```bash
sudo pacman -S --noconfirm --needed postgresql python-pip
sudo -u postgres initdb -D /var/lib/postgres/data
sudo systemctl enable --now postgresql
```

Create the database role and database using the password stored in `.env`
(so it is never typed into a terminal or committed):

```bash
DBPASS=$(grep '^DB_PASSWORD=' .env | cut -d= -f2)
sudo -u postgres psql -c "CREATE USER workshop_user WITH PASSWORD '$DBPASS';"
sudo -u postgres createdb -O workshop_user workshop_db
```

Python environment:

```bash
cd ~/Desktop/Mini_Project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Apply migrations and create the administrator account:

```bash
set -a; . ./.env; set +a
python manage.py migrate
python manage.py createsuperuser --noinput
```

Run the development server:

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/> in a browser.

## Secrets

`.env` holds the secret key, database credentials and the initial
administrator password. It is git-ignored. `.env.example` documents every
variable. Production uses `workshop.settings.prod`, which refuses to boot
with the development fallback secret key and enables secure cookie/HSTS
settings.

## Development stage status

- Stage 1 (current): project foundation, custom user model, customer
  profile, Groups-based roles, login/logout, registration, password
  reset, role dashboards skeleton.
- Later stages: services catalogue, vehicles, appointment booking,
  mechanic assignment and job cards, quotations, inventory, billing,
  notifications, reviews, reports and exports, seed data and tests.
