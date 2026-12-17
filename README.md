# AutoCare Workshop

Car Maintenance and Repair Appointment Booking & Management System.

Group 13 &middot; 4Yr BTech IT 3 &middot; Data Management & Analytics.

## Stack

- **Backend:** Python 3.14 + Django 5.2 LTS (custom User model, Groups and Permissions)
- **Database:** PostgreSQL 17 (Docker container), psycopg 3 driver, inspected with DBeaver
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

## Local database (Docker, port 5433)

The project uses its own PostgreSQL 17 container, separate from any
other database stack already running on this machine (which keeps
port 5432 busy). First-time setup, with the password taken from `.env`
so it is never typed into a terminal:

```bash
cd ~/Desktop/Mini_Project
DBPASS=$(grep '^DB_PASSWORD=' .env | cut -d= -f2)
docker run -d --name autocare-postgres --restart unless-stopped \
  -e POSTGRES_PASSWORD="$DBPASS" -p 127.0.0.1:5433:5432 \
  -v autocare_pgdata:/var/lib/postgresql/data postgres:17
docker exec autocare-postgres psql -U postgres \
  -c "CREATE ROLE workshop_user LOGIN PASSWORD '$DBPASS';"
docker exec autocare-postgres psql -U postgres \
  -c "CREATE DATABASE workshop_db OWNER workshop_user;"
```

Everyday use:

```bash
docker start autocare-postgres   # start after a reboot
docker stop autocare-postgres    # stop it
docker logs autocare-postgres    # inspect the database server log
```

`.env` must contain `DB_PORT=5433` for this setup.

### Optional: native PostgreSQL instead of Docker

If you prefer a pacman installation, install it on a free port (5432 is
taken by the existing Docker stack on this machine):

```bash
sudo pacman -S --noconfirm --needed postgresql python-pip
sudo -u postgres initdb -D /var/lib/postgres/data
# edit /var/lib/postgres/data/postgresql.conf: port = 5433
sudo systemctl enable --now postgresql
DBPASS=$(grep '^DB_PASSWORD=' .env | cut -d= -f2)
sudo -u postgres psql -c "CREATE ROLE workshop_user LOGIN PASSWORD '$DBPASS';"
sudo -u postgres createdb -O workshop_user workshop_db
```

## Python environment and application setup

```bash
cd ~/Desktop/Mini_Project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
set -a; . ./.env; set +a
python manage.py migrate
python manage.py createsuperuser --noinput
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Demo accounts (local development only)

- Administrator: username `group13admin`; password stored in `.env`
  (`DJANGO_SUPERUSER_PASSWORD`).
- Customer: username `demo_customer`; password `Wrench#Fix-2026`.

Change or remove these before any deployment.

## DBeaver connection

New PostgreSQL connection: host `127.0.0.1`, port `5433`, database
`workshop_db`, user `workshop_user`, password from `.env`.

## Secrets

`.env` holds the secret key, database credentials and the initial
administrator password. It is git-ignored. `.env.example` documents
every variable. Production uses `workshop.settings.prod`, which refuses
to boot with the development fallback secret key and enables secure
cookie/HSTS settings.

## Development stage status

- Stage 1 (current): project foundation, custom user model, customer
  profile, Groups-based roles, login/logout, registration, password
  reset, role dashboards skeleton, Dockerized PostgreSQL.
- Later stages: services catalogue, vehicles, appointment booking,
  mechanic assignment and job cards, quotations, inventory, billing,
  notifications, reviews, reports and exports, seed data and tests.
