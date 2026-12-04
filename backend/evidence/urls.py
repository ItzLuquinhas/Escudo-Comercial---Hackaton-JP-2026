from django.urls import path

from . import views

urlpatterns = [
    path("", views.EvidenceListCreateView.as_view()),
    path("report/", views.ReportView.as_view()),
    path("<int:pk>/", views.EvidenceDetailView.as_view()),
    path("<int:pk>/file/", views.EvidenceFileView.as_view()),
]
