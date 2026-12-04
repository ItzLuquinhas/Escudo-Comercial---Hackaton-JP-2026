from django.urls import path

from . import views

urlpatterns = [
    path("", views.ClaimListCreateView.as_view()),
    path("share/<str:token>/", views.ShareReportView.as_view()),
]
