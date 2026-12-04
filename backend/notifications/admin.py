from django.contrib import admin

from .models import AlertEvent, Notification


@admin.register(AlertEvent)
class AlertEventAdmin(admin.ModelAdmin):
    list_display = ("business", "level", "hazards", "starts_at", "notified_at", "opened_at", "enough_weather_app")
    list_filter = ("level",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "title", "deliveries", "created_at", "read_at")
    list_filter = ("kind",)
