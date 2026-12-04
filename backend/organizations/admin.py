from django.contrib import admin

from .models import Announcement, Membership, Organization


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    raw_id_fields = ("user",)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "city", "state", "invite_code")
    list_filter = ("kind", "state")
    readonly_fields = ("invite_code",)
    inlines = [MembershipInline]


admin.site.register(Announcement)
