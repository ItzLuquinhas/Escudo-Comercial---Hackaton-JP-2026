from django.urls import path

from . import views

urlpatterns = [
    path("equipment/", views.EquipmentListView.as_view()),
    path("equipment/<int:pk>/", views.EquipmentDetailView.as_view()),
    path("status/", views.StatusView.as_view()),
    path("start/", views.StartView.as_view()),
    path("end/", views.EndView.as_view()),
]
