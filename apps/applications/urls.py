from django.urls import path

from apps.applications.api.views import (
    ApplicationDetailView,
    ApplicationEventListView,
    ApplicationHistoryView,
    ApplicationListCreateView,
    ApplicationNoteDetailView,
    ApplicationNoteListCreateView,
)

urlpatterns = [
    path("applications/", ApplicationListCreateView.as_view(), name="application-list-create"),
    path("applications/<uuid:pk>", ApplicationDetailView.as_view(), name="application-detail"),
    # Notes
    path(
        "applications/<uuid:application_pk>/notes",
        ApplicationNoteListCreateView.as_view(),
        name="application-note-list-create",
    ),
    path(
        "applications/<uuid:application_pk>/notes/<uuid:pk>",
        ApplicationNoteDetailView.as_view(),
        name="application-note-detail",
    ),
    # Events & History
    path(
        "applications/<uuid:application_pk>/events",
        ApplicationEventListView.as_view(),
        name="application-event-list",
    ),
    path(
        "applications/<uuid:application_pk>/history",
        ApplicationHistoryView.as_view(),
        name="application-history",
    ),
]
