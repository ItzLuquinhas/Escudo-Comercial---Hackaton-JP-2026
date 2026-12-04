from django.contrib import admin

from .models import Evidence


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    # Só metadados: as fotos não são exibidas no admin por privacidade.
    list_display = ("title", "business", "category", "estimated_value", "created_at")
    exclude = ("image",)
    readonly_fields = ("sha256", "size_bytes", "width", "height", "created_at")
