from django.contrib import admin
from django.db.models import Count
from django.utils import timezone

from .models import Appointment, Doctor, Patient

# Personnalisation du site d'administration
admin.site.site_header = "Gestion des rendez-vous"
admin.site.site_title = "Administration RDV"
admin.site.index_title = "Tableau de bord"


class AppointmentInline(admin.TabularInline):
    """Affiche les rendez-vous directement dans la fiche médecin / patient."""

    model = Appointment
    extra = 0
    fields = ("date_time", "patient", "doctor", "reason", "status")
    autocomplete_fields = ("patient", "doctor")
    show_change_link = True


class UpcomingFilter(admin.SimpleListFilter):
    """Filtre personnalisé : rendez-vous passés / à venir."""

    title = "période"
    parameter_name = "periode"

    def lookups(self, request, model_admin):
        return (("upcoming", "À venir"), ("past", "Passés"))

    def queryset(self, request, queryset):
        if self.value() == "upcoming":
            return queryset.filter(date_time__gte=timezone.now())
        if self.value() == "past":
            return queryset.filter(date_time__lt=timezone.now())
        return queryset


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        "last_name",
        "first_name",
        "specialty",
        "email",
        "phone",
        "is_available",
        "appointments_count",
    )
    list_display_links = ("last_name", "first_name")
    list_editable = ("is_available",)
    list_filter = ("specialty", "is_available")
    search_fields = ("last_name", "first_name", "email")
    ordering = ("last_name",)
    list_per_page = 20
    inlines = (AppointmentInline,)
    fieldsets = (
        ("Identité", {"fields": ("first_name", "last_name", "specialty")}),
        ("Contact", {"fields": ("email", "phone")}),
        ("Statut", {"fields": ("is_available",)}),
    )
    actions = ("make_available", "make_unavailable")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_nb=Count("appointments"))

    @admin.display(description="Nb RDV", ordering="_nb")
    def appointments_count(self, obj):
        return obj._nb

    @admin.action(description="Marquer comme disponible")
    def make_available(self, request, queryset):
        n = queryset.update(is_available=True)
        self.message_user(request, f"{n} médecin(s) marqué(s) disponible(s).")

    @admin.action(description="Marquer comme indisponible")
    def make_unavailable(self, request, queryset):
        n = queryset.update(is_available=False)
        self.message_user(request, f"{n} médecin(s) marqué(s) indisponible(s).")


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("last_name", "first_name", "age", "email", "phone", "appointments_count")
    list_display_links = ("last_name", "first_name")
    search_fields = ("last_name", "first_name", "email", "phone")
    date_hierarchy = "birth_date"
    ordering = ("last_name",)
    list_per_page = 20
    inlines = (AppointmentInline,)
    fieldsets = (
        ("Identité", {"fields": ("first_name", "last_name", "birth_date")}),
        ("Contact", {"fields": ("email", "phone", "address")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_nb=Count("appointments"))

    @admin.display(description="Âge")
    def age(self, obj):
        return obj.age

    @admin.display(description="Nb RDV", ordering="_nb")
    def appointments_count(self, obj):
        return obj._nb


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("date_time", "patient", "doctor", "doctor_specialty", "reason", "status")
    list_display_links = ("date_time",)
    list_editable = ("status",)
    list_filter = ("status", "doctor__specialty", "doctor", UpcomingFilter)
    search_fields = (
        "patient__last_name",
        "patient__first_name",
        "doctor__last_name",
        "doctor__first_name",
        "reason",
    )
    date_hierarchy = "date_time"
    ordering = ("-date_time",)
    list_per_page = 20
    list_select_related = ("patient", "doctor")
    autocomplete_fields = ("patient", "doctor")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Rendez-vous", {"fields": ("patient", "doctor", "date_time", "status")}),
        ("Détails", {"fields": ("reason", "notes")}),
        (
            "Historique",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )
    actions = ("mark_confirmed", "mark_cancelled", "mark_done")

    @admin.display(description="Spécialité", ordering="doctor__specialty")
    def doctor_specialty(self, obj):
        return obj.doctor.get_specialty_display()

    def _set_status(self, request, queryset, status):
        n = queryset.update(status=status)
        label = Appointment.Status(status).label.lower()
        self.message_user(request, f"{n} rendez-vous marqué(s) « {label} ».")

    @admin.action(description="Confirmer les rendez-vous sélectionnés")
    def mark_confirmed(self, request, queryset):
        self._set_status(request, queryset, Appointment.Status.CONFIRMED)

    @admin.action(description="Annuler les rendez-vous sélectionnés")
    def mark_cancelled(self, request, queryset):
        self._set_status(request, queryset, Appointment.Status.CANCELLED)

    @admin.action(description="Marquer comme terminés")
    def mark_done(self, request, queryset):
        self._set_status(request, queryset, Appointment.Status.DONE)
