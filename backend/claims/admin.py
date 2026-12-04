from django.contrib import admin

from .models import ClaimSubmission


@admin.register(ClaimSubmission)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ("id", "business", "partner", "kind", "status", "protocol", "access_count", "created_at")
    list_filter = ("kind", "status")
    exclude = ("report",)
    readonly_fields = ("report_sha256", "consent_at", "access_count", "last_access_at", "created_at")
