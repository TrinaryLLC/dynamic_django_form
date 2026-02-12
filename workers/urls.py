from django.urls import path

from workers.views import worker_form

urlpatterns = [
    path("", worker_form, name="worker_form"),
]
