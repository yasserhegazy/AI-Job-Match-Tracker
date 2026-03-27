from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.integrations.selectors.integration_queries import (
    get_connected_account_by_id,
    get_connected_account_by_provider,
    get_connected_accounts,
    get_github_repo_by_id,
    get_github_repos,
    get_sync_runs,
)
from apps.integrations.services.github_service import (
    connect_github,
    handle_github_callback,
    sync_github_repos,
)
from apps.integrations.services.linkedin_service import (
    connect_linkedin,
    handle_linkedin_callback,
    sync_linkedin,
)
from apps.integrations.services.manage_accounts import disconnect_account

from .serializers import (
    ConnectedAccountSerializer,
    GitHubRepositorySerializer,
    IntegrationSyncRunSerializer,
    OAuthCallbackSerializer,
    OAuthConnectResponseSerializer,
    RepoUpdateSerializer,
)


# ── GitHub ────────────────────────────────────────────


class GitHubConnectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        result = connect_github(user=request.user)
        data = OAuthConnectResponseSerializer(result).data
        return Response(data, status=status.HTTP_200_OK)


class GitHubCallbackView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = OAuthCallbackSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        account = handle_github_callback(
            user=request.user,
            code=serializer.validated_data["code"],
            state=serializer.validated_data["state"],
        )
        data = ConnectedAccountSerializer(account).data
        return Response(data, status=status.HTTP_200_OK)


class GitHubSyncView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        sync_run = sync_github_repos(user=request.user)
        data = IntegrationSyncRunSerializer(sync_run).data
        return Response(data, status=status.HTTP_202_ACCEPTED)


class GitHubRepositoryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.common.enums import OAuthProvider

        account = get_connected_account_by_provider(
            user=request.user,
            provider=OAuthProvider.GITHUB,
        )
        if not account:
            return Response([], status=status.HTTP_200_OK)

        repos = get_github_repos(connected_account=account)
        data = GitHubRepositorySerializer(repos, many=True).data
        return Response(data, status=status.HTTP_200_OK)


class GitHubRepositoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, repo_id):
        from apps.common.enums import OAuthProvider
        from rest_framework.exceptions import NotFound

        account = get_connected_account_by_provider(
            user=request.user,
            provider=OAuthProvider.GITHUB,
        )
        if not account:
            raise NotFound("No active GitHub account connected.")

        repo = get_github_repo_by_id(repo_id=repo_id, connected_account=account)
        if not repo:
            raise NotFound("Repository not found.")

        serializer = RepoUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        repo.is_selected = serializer.validated_data["is_selected"]
        repo.save(update_fields=["is_selected", "updated_at"])

        data = GitHubRepositorySerializer(repo).data
        return Response(data, status=status.HTTP_200_OK)


# ── LinkedIn ──────────────────────────────────────────


class LinkedInConnectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        result = connect_linkedin(user=request.user)
        data = OAuthConnectResponseSerializer(result).data
        return Response(data, status=status.HTTP_200_OK)


class LinkedInCallbackView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = OAuthCallbackSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        account = handle_linkedin_callback(
            user=request.user,
            code=serializer.validated_data["code"],
            state=serializer.validated_data["state"],
        )
        data = ConnectedAccountSerializer(account).data
        return Response(data, status=status.HTTP_200_OK)


class LinkedInSyncView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        sync_run = sync_linkedin(user=request.user)
        data = IntegrationSyncRunSerializer(sync_run).data
        return Response(data, status=status.HTTP_202_ACCEPTED)


# ── Generic Account Management ────────────────────────


class ConnectedAccountListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        accounts = get_connected_accounts(user=request.user)
        data = ConnectedAccountSerializer(accounts, many=True).data
        return Response(data, status=status.HTTP_200_OK)


class ConnectedAccountDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, account_id):
        disconnect_account(user=request.user, account_id=account_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SyncRunListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, account_id):
        account = get_connected_account_by_id(user=request.user, account_id=account_id)
        if not account:
            from rest_framework.exceptions import NotFound

            raise NotFound("Connected account not found.")

        runs = get_sync_runs(connected_account=account)
        data = IntegrationSyncRunSerializer(runs, many=True).data
        return Response(data, status=status.HTTP_200_OK)
