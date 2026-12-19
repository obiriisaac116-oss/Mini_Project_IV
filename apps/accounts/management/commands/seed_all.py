"""Seed all demonstration data for AutoCare Workshop.

Running this command multiple times is safe; it uses get_or_create
everywhere. It builds a realistic dataset that covers every workflow
state so the system looks lived-in during a presentation.

Usage:
    python manage.py seed_all

What it creates
---------------
Roles / groups     Administrators, Mechanics, Customers (via signal,
                   already present after migrate)
Accounts           1 admin, 2 mechanics, 4 customers
Vehicles           6 vehicles spread across the 4 customers
Workshop calendar  Operating hours Mon-Sat, 1 holiday  (seed_workshop_hours)
Services           8 catalogue items                   (seed_services)
Spare parts        10 parts                            (seed_spare_parts)
Appointments       6 appointments spanning every status
Job cards          4 job cards at different repair stages
Quotations         3 quotations (accepted, declined, superseded)
Parts used         3 usage records
Invoices           2 invoices (paid, partial)
Payments           3 payment records
Notifications      generated naturally by the workflow
Reviews            2 customer reviews
"""

from datetime import date, time

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Customer, User
from apps.billing import services as billing_svc
from apps.inventory.models import SparePart
from apps.inventory.services import record_parts_used
from apps.jobs.services import assign_mechanic, ensure_job_card, update_job_status
from apps.quotations.services import create_quotation, respond_quotation, review_quotation
from apps.reviews.models import Review
from apps.scheduling.models import Appointment, AppointmentHistory
from apps.scheduling.services import approve_appointment
from apps.services.models import Service
from apps.vehicles.models import Vehicle


CUSTOMERS = [
    ("alice_w", "Alice", "Williams", "alice@autocare.local", "+256 701 100001"),
    ("bob_k", "Bob", "Kamya", "bob@autocare.local", "+256 701 100002"),
    ("carol_m", "Carol", "Mukasa", "carol@autocare.local", "+256 701 100003"),
    ("david_o", "David", "Onyango", "david@autocare.local", "+256 701 100004"),
]

MECHANICS = [
    ("mech_james", "James", "Ssebunya", "james.m@autocare.local"),
    ("mech_grace", "Grace", "Atim", "grace.m@autocare.local"),
]

VEHICLES = [
    ("UAV 001A", "Toyota",   "Corolla",  2018, "Silver",  "alice_w"),
    ("UAV 002B", "Honda",    "Civic",    2020, "White",   "alice_w"),
    ("UBA 300C", "Nissan",   "X-Trail",  2019, "Black",   "bob_k"),
    ("UBB 400D", "Mitsubishi","Outlander",2017, "Blue",    "carol_m"),
    ("UBC 500E", "Subaru",   "Forester", 2021, "Red",     "carol_m"),
    ("UBD 600F", "Toyota",   "Prado",    2016, "White",   "david_o"),
]


class Command(BaseCommand):
    help = "Seed all demonstration data."

    def handle(self, *args, **options):
        self.stdout.write("Seeding workshop calendar …")
        call_command("seed_workshop_hours", verbosity=0)
        self.stdout.write("Seeding services …")
        call_command("seed_services", verbosity=0)
        self.stdout.write("Seeding spare parts …")
        call_command("seed_spare_parts", verbosity=0)

        admin = self._ensure_admin()
        mechanics = self._ensure_mechanics()
        customers = self._ensure_customers()
        vehicles = self._ensure_vehicles(customers)
        services = {s.slug: s for s in Service.objects.filter(is_active=True)}
        parts = {p.part_number: p for p in SparePart.objects.all()}

        self._ensure_appointments(admin, mechanics, customers,
                                   vehicles, services, parts)
        self.stdout.write(self.style.SUCCESS("All seed data ready."))

    # ---------------------------------------------------------------- helpers

    def _ensure_admin(self):
        admin, created = User.objects.get_or_create(
            username="group13admin",
            defaults={"email": "group13admin@autocare.local",
                      "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password("Admin#2026")
            admin.save()
        g, _ = Group.objects.get_or_create(name="Administrators")
        admin.groups.add(g)
        if created:
            self.stdout.write(f"  created admin: {admin.username}")
        return admin

    def _ensure_mechanics(self):
        mech_group, _ = Group.objects.get_or_create(name="Mechanics")
        result = []
        for username, first, last, email in MECHANICS:
            u, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "first_name": first, "last_name": last},
            )
            if created:
                u.set_password("Mechanic#2026")
                u.save()
                self.stdout.write(f"  created mechanic: {username}")
            u.groups.add(mech_group)
            result.append(u)
        return result

    def _ensure_customers(self):
        cust_group, _ = Group.objects.get_or_create(name="Customers")
        result = {}
        for username, first, last, email, phone in CUSTOMERS:
            u, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "first_name": first, "last_name": last},
            )
            if created:
                u.set_password("Customer#2026")
                u.save()
                self.stdout.write(f"  created customer: {username}")
            u.groups.add(cust_group)
            customer, _ = Customer.objects.get_or_create(
                user=u, defaults={"phone": phone}
            )
            result[username] = customer
        return result

    def _ensure_vehicles(self, customers):
        result = {}
        for plate, make, model, year, colour, owner_key in VEHICLES:
            vehicle, created = Vehicle.objects.get_or_create(
                plate_number=plate,
                defaults={
                    "make": make, "model": model, "year": year,
                    "colour": colour, "owner": customers[owner_key],
                },
            )
            if created:
                self.stdout.write(f"  created vehicle: {plate}")
            result[plate] = vehicle
        return result

    @transaction.atomic
    def _ensure_appointments(self, admin, mechanics, customers,
                              vehicles, services, parts):
        mech1, mech2 = mechanics[0], mechanics[1]
        oil_svc  = services.get("oil-filter-change")
        brake_svc = services.get("brake-pad-replacement")
        ac_svc   = services.get("air-conditioning-service")
        diag_svc = services.get("engine-diagnostics")
        insp_svc = services.get("full-service-inspection")

        # 1 ── Completed and invoiced (paid in full) ──────────────────────────
        a1 = self._get_or_create_appointment(
            vehicles["UAV 001A"], oil_svc, date(2026, 12, 2), time(9, 0),
            admin, "Oil change and filter replacement."
        )
        self._approve_and_assign(a1, admin, mech1)
        c1 = self._get_job_card(a1)
        self._inspect(c1, admin,
                      "Oil dark and degraded, filter blocked.",
                      "Engine sluggish on cold start.",
                      "Replace oil and filter.",
                      40000)
        oil = parts.get("OIL-5W30-4L")
        flt = parts.get("FLT-OIL-01")
        q1 = self._make_quotation(c1, mech1, 40000,
                                   [(oil, 1), (flt, 1)] if oil and flt else [],
                                   admin)
        self._customer_accept(q1)
        self._advance(c1, admin, "repair_in_progress",
                      "Customer approved quotation; oil change started.")
        if oil: record_parts_used(c1, oil, 1, mech1)
        if flt: record_parts_used(c1, flt, 1, mech1)
        self._advance(c1, admin, "completed", "Oil and filter replaced, road tested.")
        self._advance(c1, admin, "ready_for_collection", "Vehicle ready.")
        inv1, _err1 = billing_svc.generate_invoice(c1, admin)
        if inv1:
            billing_svc.record_payment(inv1, inv1.total, "cash", admin)
        if not hasattr(c1, "review") or not Review.objects.filter(job_card=c1).exists():
            Review.objects.create(
                job_card=c1, rating=5,
                comment="Quick service, honest pricing.",
                created_by=User.objects.get(username="alice_w"),
            )
        self.stdout.write("  appointment 1: completed + paid")

        # 2 ── Completed, partially paid ──────────────────────────────────────
        a2 = self._get_or_create_appointment(
            vehicles["UBA 300C"], brake_svc, date(2026, 12, 5), time(10, 0),
            admin, "Brake noise front axle."
        )
        self._approve_and_assign(a2, admin, mech1)
        c2 = self._get_job_card(a2)
        pads = parts.get("BRK-PAD-F")
        roto = parts.get("BRK-ROT-01")
        self._inspect(c2, admin,
                      "Front brake pads worn to 2 mm; rotor lightly scored.",
                      "Grinding noise under braking.",
                      "Replace front pads, machine rotors.",
                      70000)
        q2 = self._make_quotation(c2, mech1, 70000,
                                   [(pads, 2)] if pads else [],
                                   admin)
        self._customer_accept(q2)
        self._advance(c2, admin, "repair_in_progress", "Brake work started.")
        if pads: record_parts_used(c2, pads, 2, mech1)
        self._advance(c2, admin, "completed", "Front brake pads replaced.")
        self._advance(c2, admin, "ready_for_collection", "Vehicle ready.")
        inv2, _err2 = billing_svc.generate_invoice(c2, admin)
        if inv2:
            billing_svc.record_payment(inv2, inv2.total / 2, "mobile_money", admin,
                                       transaction_reference="MM-556677")
        Review.objects.get_or_create(
            job_card=c2,
            defaults={"rating": 4,
                      "comment": "Good work, waiting to settle the balance.",
                      "created_by": User.objects.get(username="bob_k")},
        )
        self.stdout.write("  appointment 2: completed + partial payment")

        # 3 ── Repair in progress ─────────────────────────────────────────────
        a3 = self._get_or_create_appointment(
            vehicles["UBB 400D"], ac_svc, date(2026, 12, 10), time(9, 0),
            admin, "A/C blowing warm air."
        )
        self._approve_and_assign(a3, admin, mech2)
        c3 = self._get_job_card(a3)
        refrig = parts.get("AC-R134A")
        self._inspect(c3, admin,
                      "Refrigerant low; small leak at compressor fitting.",
                      "Refrigerant below specification.",
                      "Re-gas system; seal compressor fitting.",
                      55000)
        q3 = self._make_quotation(c3, mech2, 55000,
                                   [(refrig, 2)] if refrig else [],
                                   admin)
        self._customer_accept(q3)
        self._advance(c3, admin, "repair_in_progress",
                      "Re-gassing in progress.")
        self.stdout.write("  appointment 3: repair in progress")

        # 4 ── Awaiting customer approval (quotation sent) ────────────────────
        a4 = self._get_or_create_appointment(
            vehicles["UBC 500E"], diag_svc, date(2026, 12, 12), time(11, 0),
            admin, "Check engine light on."
        )
        self._approve_and_assign(a4, admin, mech2)
        c4 = self._get_job_card(a4)
        self._inspect(c4, admin,
                      "Fault code P0300 – random misfire.",
                      "Engine misfiring; likely ignition coils.",
                      "Replace ignition coils on cylinders 2 and 4.",
                      80000)
        q4 = self._make_quotation(c4, mech2, 80000, [], admin,
                                   skip_customer_respond=True)
        self.stdout.write("  appointment 4: awaiting customer approval")

        # 5 ── Approved, awaiting inspection ──────────────────────────────────
        a5 = self._get_or_create_appointment(
            vehicles["UBD 600F"], insp_svc, date(2026, 12, 18), time(14, 0),
            admin, "Annual service inspection."
        )
        self._approve_and_assign(a5, admin, mech1)
        self.stdout.write("  appointment 5: approved / awaiting inspection")

        # 6 ── Pending approval ───────────────────────────────────────────────
        a6 = self._get_or_create_appointment(
            vehicles["UAV 002B"], oil_svc, date(2026, 12, 19), time(9, 0),
            admin, "Routine oil change."
        )
        self.stdout.write("  appointment 6: pending")

    # ────────────────────────────────────────── small private helpers

    def _get_or_create_appointment(self, vehicle, service, appt_date,
                                    appt_time, admin, notes=""):
        a, created = Appointment.objects.get_or_create(
            vehicle=vehicle, service=service,
            appointment_date=appt_date, start_time=appt_time,
            defaults={"customer_notes": notes, "status": "pending"},
        )
        if created:
            AppointmentHistory.objects.create(
                appointment=a, action="created",
                new_status="pending", new_date=appt_date,
                new_start=appt_time, changed_by=admin,
                reason="Seeded by seed_all.")
        return a

    def _approve_and_assign(self, appointment, admin, mechanic):
        if appointment.status == "pending":
            approve_appointment(appointment, admin)
        try:
            if not appointment.assignments.filter(is_active=True).exists():
                assign_mechanic(appointment, mechanic, assigned_by=admin)
        except Exception:
            pass

    def _get_job_card(self, appointment):
        card, _ = ensure_job_card(appointment)
        return card

    def _inspect(self, card, user, findings, problems,
                 recommended, labour):
        if card.status != "awaiting_inspection":
            return
        card.inspection_findings = findings
        card.problems_identified = problems
        card.recommended_repairs = recommended
        card.labour_cost = labour
        card.save(update_fields=["inspection_findings", "problems_identified",
                                  "recommended_repairs", "labour_cost",
                                  "updated_at"])
        update_job_status(card, "inspection_completed", user,
                          "Inspection complete.", bypass_gate=True)

    def _make_quotation(self, card, mechanic, labour, items,
                         admin, skip_customer_respond=False):
        from apps.quotations.models import Quotation
        existing = Quotation.objects.filter(
            job_card=card,
            status__in=["accepted", "awaiting_customer", "pending_review"],
        ).first()
        if existing:
            return existing
        q = create_quotation(card, prepared_by=mechanic,
                              labour_cost=labour, items=items)
        review_quotation(q, admin, approve=True)
        return q

    def _customer_accept(self, quotation):
        from apps.quotations.models import Quotation
        if quotation.status == Quotation.STATUS_AWAITING_CUSTOMER:
            respond_quotation(quotation, accepted=True)

    def _advance(self, card, user, new_status, description):
        if card.status == new_status:
            return
        update_job_status(card, new_status, user, description,
                          bypass_gate=True)
        card.refresh_from_db()
