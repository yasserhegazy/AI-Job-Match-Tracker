from django.urls import path

from .api.views import (
    ConnectedAccountDetailView,
    ConnectedAccountListView,
    GitHubCallbackView,
    GitHubConnectView,
    GitHubRepositoryDetailView,
    GitHubRepositoryListView,
    GitHubSyncView,
    LinkedInCallbackView,
    LinkedInConnectView,
    LinkedInSyncView,
    SyncRunListView,
)

urlpatterns = [
    # GitHub
    path("integrations/github/connect", GitHubConnectView.as_view(), name="github-connect"),
    path("integrations/github/callback", GitHubCallbackView.as_view(), name="github-callback"),
    path("integrations/github/sync", GitHubSyncView.as_view(), name="github-sync"),
    path("integrations/github/repositories", GitHubRepositoryListView.as_view(), name="github-repos"),
    path(
        "integrations/github/repositories/<uuid:repo_id>",
        GitHubRepositoryDetailView.as_view(),
        name="github-repo-detail",
    ),
    # LinkedIn
    path("integrations/linkedin/connect", LinkedInConnectView.as_view(), name="linkedin-connect"),
    path("integrations/linkedin/callback", LinkedInCallbackView.as_view(), name="linkedin-callback"),
    path("integrations/linkedin/sync", LinkedInSyncView.as_view(), name="linkedin-sync"),
    # Account management
    path("integrations/", ConnectedAccountListView.as_view(), name="integrations-list"),
    path(
        "integrations/<uuid:account_id>",
        ConnectedAccountDetailView.as_view(),
        name="integrations-detail",
    ),
    path(
        "integrations/<uuid:account_id>/sync-runs",
        SyncRunListView.as_view(),
        name="integrations-sync-runs",
    ),
]
