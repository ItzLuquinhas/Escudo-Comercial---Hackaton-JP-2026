from django.urls import path

from . import views

urlpatterns = [
    path("business/", views.BusinessView.as_view()),
    path("checklist/", views.ChecklistView.as_view()),
    path("checklist/<int:pk>/", views.ChecklistItemView.as_view()),
]
