from django.contrib import admin

from .models import Partner


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "city", "state", "featured", "active", "integration", "demo")
    list_filter = ("kind", "state", "featured", "active", "integration")
    search_fields = ("name", "city")
    readonly_fields = ("signing_secret",)
    fieldsets = (
        (None, {"fields": ("kind", "name", "description", "featured", "active", "demo")}),
        ("Contato e local", {"fields": ("phone", "whatsapp", "contact_email", "city", "state", "latitude", "longitude")}),
        ("Integração (seguradoras e crédito)", {
            "fields": ("integration", "webhook_url", "secret_version", "signing_secret"),
            "description": "O segredo de assinatura é entregue ao parceiro por canal seguro para ele validar os webhooks. "
                           "Para trocá-lo, aumente 'secret_version'.",
        }),
    )
