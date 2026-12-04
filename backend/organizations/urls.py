from django.urls import path

from . import views

urlpatterns = [
    path("mine/", views.MineView.as_view()),
    path("join/", views.JoinView.as_view()),
    path("<int:pk>/membership/", views.MembershipView.as_view()),
    path("<int:pk>/overview/", views.OverviewView.as_view()),
    path("<int:pk>/announce/", views.AnnounceView.as_view()),
]
