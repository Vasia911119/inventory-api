from django.urls import path

from employees.views import login
from health.views import health

urlpatterns = [
    path("health", health),
    path("login", login),
]
