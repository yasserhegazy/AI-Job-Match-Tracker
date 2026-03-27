import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.common.enums import OAuthProvider, SyncStatus, SyncType
from apps.integrations.models import (
    ConnectedAccount,
    GitHubRepository,
    GitHubRepositorySkill,
    IntegrationSyncRun,
    LinkedInProfileSnapshot,
)
from apps.profiles.models import Skill

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="integrations@example.com", password="testpass123")


@pytest.fixture
def github_account(user):
    return ConnectedAccount.objects.create(
        user=user,
        provider=OAuthProvider.GITHUB,
        provider_user_id="12345",
        display_name="octocat",
        email="octocat@github.com",
        connected_at=timezone.now(),
    )


@pytest.fixture
def linkedin_account(user):
    return ConnectedAccount.objects.create(
        user=user,
        provider=OAuthProvider.LINKEDIN,
        provider_user_id="ln-67890",
        display_name="Jane Doe",
        connected_at=timezone.now(),
    )


# ── ConnectedAccount ─────────────────────────────────


@pytest.mark.django_db
class TestConnectedAccount:
    def test_create_connected_account(self, github_account):
        assert github_account.provider == OAuthProvider.GITHUB
        assert github_account.display_name == "octocat"
        assert github_account.is_active is True
        assert github_account.id is not None

    def test_unique_user_provider_constraint(self, github_account, user):
        with pytest.raises(Exception):
            ConnectedAccount.objects.create(
                user=user,
                provider=OAuthProvider.GITHUB,
                provider_user_id="99999",
                connected_at=timezone.now(),
            )

    def test_str_representation(self, github_account):
        assert "github" in str(github_account).lower()


# ── IntegrationSyncRun ────────────────────────────────


@pytest.mark.django_db
class TestIntegrationSyncRun:
    def test_create_sync_run(self, github_account):
        run = IntegrationSyncRun.objects.create(
            connected_account=github_account,
            sync_type=SyncType.REPOSITORIES,
        )
        assert run.status == SyncStatus.PENDING
        assert run.items_synced == 0

    def test_sync_run_status_transitions(self, github_account):
        run = IntegrationSyncRun.objects.create(
            connected_account=github_account,
            sync_type=SyncType.REPOSITORIES,
        )
        run.status = SyncStatus.IN_PROGRESS
        run.started_at = timezone.now()
        run.save()
        run.refresh_from_db()
        assert run.status == SyncStatus.IN_PROGRESS

    def test_str_representation(self, github_account):
        run = IntegrationSyncRun.objects.create(
            connected_account=github_account,
            sync_type=SyncType.REPOSITORIES,
        )
        assert "repositories" in str(run).lower()


# ── GitHubRepository ──────────────────────────────────


@pytest.mark.django_db
class TestGitHubRepository:
    def test_create_repository(self, github_account):
        repo = GitHubRepository.objects.create(
            connected_account=github_account,
            github_repo_id=1001,
            name="my-project",
            full_name="octocat/my-project",
            html_url="https://github.com/octocat/my-project",
            synced_at=timezone.now(),
        )
        assert repo.full_name == "octocat/my-project"
        assert repo.is_selected is False
        assert repo.fork is False

    def test_unique_account_repo_constraint(self, github_account):
        GitHubRepository.objects.create(
            connected_account=github_account,
            github_repo_id=2002,
            name="repo",
            full_name="octocat/repo",
            html_url="https://github.com/octocat/repo",
            synced_at=timezone.now(),
        )
        with pytest.raises(Exception):
            GitHubRepository.objects.create(
                connected_account=github_account,
                github_repo_id=2002,
                name="repo-dup",
                full_name="octocat/repo-dup",
                html_url="https://github.com/octocat/repo-dup",
                synced_at=timezone.now(),
            )


# ── GitHubRepositorySkill ─────────────────────────────


@pytest.mark.django_db
class TestGitHubRepositorySkill:
    def test_create_repo_skill(self, github_account):
        repo = GitHubRepository.objects.create(
            connected_account=github_account,
            github_repo_id=3003,
            name="skill-repo",
            full_name="octocat/skill-repo",
            html_url="https://github.com/octocat/skill-repo",
            synced_at=timezone.now(),
        )
        skill = Skill.objects.create(slug="python", display_name="Python", category="language")
        repo_skill = GitHubRepositorySkill.objects.create(
            repository=repo,
            skill=skill,
            confidence=0.95,
            source="language",
        )
        assert float(repo_skill.confidence) == 0.95
        assert repo_skill.source == "language"

    def test_unique_repo_skill_constraint(self, github_account):
        repo = GitHubRepository.objects.create(
            connected_account=github_account,
            github_repo_id=4004,
            name="unique-repo",
            full_name="octocat/unique-repo",
            html_url="https://github.com/octocat/unique-repo",
            synced_at=timezone.now(),
        )
        skill = Skill.objects.create(slug="javascript", display_name="JavaScript")
        GitHubRepositorySkill.objects.create(repository=repo, skill=skill)
        with pytest.raises(Exception):
            GitHubRepositorySkill.objects.create(repository=repo, skill=skill)


# ── LinkedInProfileSnapshot ───────────────────────────


@pytest.mark.django_db
class TestLinkedInProfileSnapshot:
    def test_create_snapshot(self, linkedin_account):
        snapshot = LinkedInProfileSnapshot.objects.create(
            connected_account=linkedin_account,
            raw_payload={"sub": "ln-67890", "name": "Jane Doe"},
            headline="Senior Engineer",
            current_company="Acme Corp",
            current_title="Staff Engineer",
            snapshot_at=timezone.now(),
        )
        assert snapshot.headline == "Senior Engineer"
        assert snapshot.raw_payload["name"] == "Jane Doe"
