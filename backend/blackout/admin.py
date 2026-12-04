from django.contrib import admin

from .models import Equipment, OutageSession

admin.site.register(Equipment)
admin.site.register(OutageSession)
