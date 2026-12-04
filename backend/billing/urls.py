from django.urls import path

from . import views

urlpatterns = [
    path("plan/", views.PlanView.as_view()),
    path("checkout/", views.CheckoutView.as_view()),
    path("cancel/", views.CancelView.as_view()),
]
