from django.urls import path

from . import views

urlpatterns = [
    path("", views.InboxView.as_view()),
    path("read-all/", views.MarkReadView.as_view()),
    path("<int:pk>/read/", views.MarkReadView.as_view()),
    path("prefs/", views.PrefsView.as_view()),
    path("vapid-key/", views.VapidKeyView.as_view()),
    path("push/", views.PushSubscribeView.as_view()),
    path("pending-feedback/", views.PendingFeedbackView.as_view()),
    path("events/<int:pk>/feedback/", views.EventFeedbackView.as_view()),
    path("metrics/hypothesis/", views.HypothesisMetricsView.as_view()),
]
