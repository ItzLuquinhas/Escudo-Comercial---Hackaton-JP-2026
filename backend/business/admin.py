from django.contrib import admin

from .models import Business, ChecklistItem


class ChecklistInline(admin.TabularInline):
    model = ChecklistItem
    extra = 0


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ("name", "sector", "city", "state", "owner", "team_size")
    list_filter = ("sector", "state")
    search_fields = ("name", "city", "owner__email")
    inlines = [ChecklistInline]
