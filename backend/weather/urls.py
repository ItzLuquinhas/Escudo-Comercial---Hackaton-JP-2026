from django.urls import path

from . import views

urlpatterns = [
    path("risk/", views.RiskView.as_view()),
    path("geocode/", views.GeocodeView.as_view()),
]
