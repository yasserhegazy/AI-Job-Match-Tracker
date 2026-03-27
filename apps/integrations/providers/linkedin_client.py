import logging
from urllib.parse import urlencode

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

LINKEDIN_AUTHORIZE_URL = "https://www.linkedin.com/oauth/v2/authorization"
LINKEDIN_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LINKEDIN_API_BASE = "https://api.linkedin.com/v2"


class LinkedInAPIClient:
    """Isolated HTTP client for LinkedIn OAuth and API calls."""

    def __init__(self, access_token: str | None = None):
        self.access_token = access_token
        self.session = requests.Session()
        if access_token:
            self.session.headers.update({
                "Authorization": f"Bearer {access_token}",
            })

    @staticmethod
    def get_authorization_url(*, state: str) -> str:
        """Build the LinkedIn OAuth authorization redirect URL."""
        params = {
            "response_type": "code",
            "client_id": getattr(settings, "LINKEDIN_CLIENT_ID", ""),
            "redirect_uri": getattr(settings, "LINKEDIN_CALLBACK_URL", ""),
            "scope": "openid profile email",
            "state": state,
        }
        return f"{LINKEDIN_AUTHORIZE_URL}?{urlencode(params)}"

    @staticmethod
    def exchange_code_for_token(*, code: str) -> dict:
        """Exchange an authorization code for an access token."""
        response = requests.post(
            LINKEDIN_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": getattr(settings, "LINKEDIN_CLIENT_ID", ""),
                "client_secret": getattr(settings, "LINKEDIN_CLIENT_SECRET", ""),
                "redirect_uri": getattr(settings, "LINKEDIN_CALLBACK_URL", ""),
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
        if "error" in data:
            logger.error("LinkedIn token exchange failed: %s", data)
            raise ValueError(data.get("error_description", data["error"]))
        return data

    def get_profile(self) -> dict:
        """Fetch the authenticated user's LinkedIn profile."""
        response = self.session.get(
            f"{LINKEDIN_API_BASE}/userinfo",
            timeout=15,
        )
        response.raise_for_status()
        return response.json()
