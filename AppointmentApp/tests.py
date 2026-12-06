from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment, Doctor, Patient


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.doctor = Doctor.objects.create(
            first_name="Sami", last_name="Ben Ali", email="sami@example.com"
        )
        cls.patient = Patient.objects.create(
            first_name="Lina", last_name="Trabelsi",
            birth_date=date(2000, 5, 10), email="lina@example.com",
        )
        cls.appt = Appointment.objects.create(
            patient=cls.patient, doctor=cls.doctor,
            date_time=timezone.now() + timedelta(days=2), reason="Contrôle",
        )


class ModelTests(BaseData):
    def test_past_appointment_rejected(self):
        a = Appointment(patient=self.patient, doctor=self.doctor,
                        date_time=timezone.now() - timedelta(days=1), reason="x")
        with self.assertRaises(ValidationError):
            a.full_clean()

    def test_unavailable_doctor_rejected(self):
        d = Doctor.objects.create(first_name="A", last_name="B",
                                  email="b@example.com", is_available=False)
        a = Appointment(patient=self.patient, doctor=d,
                        date_time=timezone.now() + timedelta(days=1), reason="x")
        with self.assertRaises(ValidationError):
            a.full_clean()

    def test_future_birth_date_rejected(self):
        p = Patient(first_name="X", last_name="Y", email="x@example.com",
                    birth_date=date.today() + timedelta(days=1))
        with self.assertRaises(ValidationError):
            p.full_clean()


class AdminTests(BaseData):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin", "admin@example.com", "pass")
        self.client.force_login(self.admin)

    def test_changelists_and_forms_load(self):
        for model in ("doctor", "patient", "appointment"):
            for view in ("changelist", "add"):
                url = reverse(f"admin:AppointmentApp_{model}_{view}")
                self.assertEqual(self.client.get(url).status_code, 200, url)
        url = reverse("admin:AppointmentApp_appointment_changelist")
        for q in ("?q=Lina", "?periode=upcoming", "?periode=past", "?status__exact=PENDING"):
            self.assertEqual(self.client.get(url + q).status_code, 200, q)
        for model, obj in (("doctor", self.doctor), ("patient", self.patient), ("appointment", self.appt)):
            url = reverse(f"admin:AppointmentApp_{model}_change", args=[obj.pk])
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_confirm_action(self):
        url = reverse("admin:AppointmentApp_appointment_changelist")
        self.client.post(url, {"action": "mark_confirmed", "_selected_action": [self.appt.pk]})
        self.appt.refresh_from_db()
        self.assertEqual(self.appt.status, Appointment.Status.CONFIRMED)
