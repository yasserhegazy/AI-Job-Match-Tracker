import logging
from urllib.parse import urlencode

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_API_BASE = "https://api.github.com"


class GitHubAPIClient:
    """Isolated HTTP client for GitHub OAuth and API calls."""

    def __init__(self, access_token: str | None = None):
        self.access_token = access_token
        self.session = requests.Session()
        if access_token:
            self.session.headers.update({
                "Authorization": f"token {access_token}",
                "Accept": "application/vnd.github+json",
            })

    @staticmethod
    def get_authorization_url(*, state: str) -> str:
        """Build the GitHub OAuth authorization redirect URL."""
        params = {
            "client_id": getattr(settings, "GITHUB_CLIENT_ID", ""),
            "redirect_uri": getattr(settings, "GITHUB_CALLBACK_URL", ""),
            "scope": "read:user user:email repo",
            "state": state,
        }
        return f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"

    @staticmethod
    def exchange_code_for_token(*, code: str) -> dict:
        """Exchange an authorization code for an access token."""
        response = requests.post(
            GITHUB_TOKEN_URL,
            json={
                "client_id": getattr(settings, "GITHUB_CLIENT_ID", ""),
                "client_secret": getattr(settings, "GITHUB_CLIENT_SECRET", ""),
                "code": code,
            },
            headers={"Accept": "application/json"},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
        if "error" in data:
            logger.error("GitHub token exchange failed: %s", data)
            raise ValueError(data.get("error_description", data["error"]))
        return data

    def get_authenticated_user(self) -> dict:
        """Fetch the authenticated user's profile from GitHub."""
        response = self.session.get(f"{GITHUB_API_BASE}/user", timeout=15)
        response.raise_for_status()
        return response.json()

    def get_user_emails(self) -> list[dict]:
        """Fetch the authenticated user's email addresses."""
        response = self.session.get(f"{GITHUB_API_BASE}/user/emails", timeout=15)
        response.raise_for_status()
        return response.json()

    def get_user_repos(self, *, per_page: int = 100, page: int = 1) -> list[dict]:
        """Fetch the authenticated user's repositories."""
        response = self.session.get(
            f"{GITHUB_API_BASE}/user/repos",
            params={
                "per_page": per_page,
                "page": page,
                "sort": "pushed",
                "affiliation": "owner",
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()
