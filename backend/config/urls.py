from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/", include("core.urls")),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("business.urls")),
    path("api/weather/", include("weather.urls")),
    path("api/billing/", include("billing.urls")),
    path("api/blackout/", include("blackout.urls")),
    path("api/directory/", include("directory.urls")),
    path("api/evidence/", include("evidence.urls")),
    path("api/claims/", include("claims.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/orgs/", include("organizations.urls")),
]
