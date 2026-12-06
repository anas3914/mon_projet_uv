from datetime import date

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Doctor(models.Model):
    class Specialty(models.TextChoices):
        GENERAL = "GEN", "Médecine générale"
        CARDIOLOGY = "CAR", "Cardiologie"
        DERMATOLOGY = "DER", "Dermatologie"
        PEDIATRICS = "PED", "Pédiatrie"
        DENTISTRY = "DEN", "Dentisterie"
        OPHTHALMOLOGY = "OPH", "Ophtalmologie"

    first_name = models.CharField("prénom", max_length=100)
    last_name = models.CharField("nom", max_length=100)
    specialty = models.CharField(
        "spécialité", max_length=3, choices=Specialty.choices, default=Specialty.GENERAL
    )
    email = models.EmailField("email", unique=True)
    phone = models.CharField("téléphone", max_length=20, blank=True)
    is_available = models.BooleanField("disponible", default=True)

    class Meta:
        verbose_name = "médecin"
        verbose_name_plural = "médecins"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"Dr {self.first_name} {self.last_name}"


class Patient(models.Model):
    first_name = models.CharField("prénom", max_length=100)
    last_name = models.CharField("nom", max_length=100)
    birth_date = models.DateField("date de naissance")
    email = models.EmailField("email", unique=True)
    phone = models.CharField("téléphone", max_length=20, blank=True)
    address = models.TextField("adresse", blank=True)

    class Meta:
        verbose_name = "patient"
        verbose_name_plural = "patients"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        today = date.today()
        b = self.birth_date
        return today.year - b.year - ((today.month, today.day) < (b.month, b.day))

    def clean(self):
        if self.birth_date and self.birth_date > date.today():
            raise ValidationError(
                {"birth_date": "La date de naissance ne peut pas être dans le futur."}
            )


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "En attente"
        CONFIRMED = "CONFIRMED", "Confirmé"
        CANCELLED = "CANCELLED", "Annulé"
        DONE = "DONE", "Terminé"

    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name="appointments", verbose_name="patient"
    )
    doctor = models.ForeignKey(
        Doctor, on_delete=models.CASCADE, related_name="appointments", verbose_name="médecin"
    )
    date_time = models.DateTimeField("date et heure")
    reason = models.CharField("motif", max_length=255)
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.PENDING
    )
    notes = models.TextField("notes", blank=True)
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        verbose_name = "rendez-vous"
        verbose_name_plural = "rendez-vous"
        ordering = ["-date_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "date_time"], name="unique_doctor_slot"
            )
        ]

    def __str__(self):
        return f"{self.patient} — {self.doctor} ({self.date_time:%d/%m/%Y %H:%M})"

    def clean(self):
        # Only new appointments must be in the future; past ones can still be edited.
        if self._state.adding and self.date_time and self.date_time < timezone.now():
            raise ValidationError(
                {"date_time": "Un rendez-vous ne peut pas être pris dans le passé."}
            )
        if self._state.adding and self.doctor_id and not self.doctor.is_available:
            raise ValidationError({"doctor": "Ce médecin n'est pas disponible."})
