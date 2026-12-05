from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from rest_framework.routers import SimpleRouter

from journals.views import (
    JournalEntryViewSet,
    LoginView,
    RegistrationView,
    current_user,
    logout,
)

router = SimpleRouter()
router.register("journals", JournalEntryViewSet, basename="journal")

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="admin:journals_journalentry_changelist")),
    path("admin/", admin.site.urls),
    path("api/v1/auth/register/", RegistrationView.as_view(), name="api-register"),
    path("api/v1/auth/login/", LoginView.as_view(), name="api-login"),
    path("api/v1/auth/me/", current_user, name="api-me"),
    path("api/v1/auth/logout/", logout, name="api-logout"),
    path("api/v1/", include(router.urls)),
]
