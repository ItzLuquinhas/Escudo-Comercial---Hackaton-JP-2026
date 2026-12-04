from django.urls import path

from . import views

urlpatterns = [
    path("businesses/", views.BusinessListView.as_view()),
    path("businesses/<int:pk>/", views.BusinessDetailView.as_view()),
    path("checklist/", views.ChecklistView.as_view()),
    path("checklist/<int:pk>/", views.ChecklistItemView.as_view()),
]
