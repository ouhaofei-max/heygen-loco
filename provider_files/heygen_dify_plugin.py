from typing import Any
import re
import warnings

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class HeygenDifyPluginProvider(ToolProvider):
    """Provider class for HeyGen Dify plugin.

    Validates the provided credentials for the tool. Currently it verifies that
    the `heygen_api_key` value exists, is a non-empty string and roughly matches
    the expected API key pattern (alphanumeric + dashes, length sanity check).
    """

    # HeyGen keys can be base64-like; allow URL-safe base64 chars and optional padding.
    API_KEY_RE = re.compile(r"^[A-Za-z0-9_\-]+=*$", re.ASCII)

    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Validate provided credentials.

        Behavior:
        - credentials must be a dict
        - heygen_api_key must be a non-empty string
        - length is checked strictly (16..256)
        - format mismatch will emit a warning but not block provider initialization
        """
        if not isinstance(credentials, dict):
            raise ToolProviderCredentialValidationError("credentials must be a dict")

        api_key = credentials.get("heygen_api_key")
        if not api_key or not isinstance(api_key, str):
            raise ToolProviderCredentialValidationError(
                "heygen_api_key is required and must be a non-empty string. "
                "Provide it via environment variable HEYGEN_API_KEY or in the plugin configuration."
            )

        # Length sanity check: keys that are too short/long are likely invalid.
        key_len = len(api_key)
        if key_len < 16 or key_len > 256:
            raise ToolProviderCredentialValidationError(
                f"heygen_api_key length looks invalid ({key_len}); expected between 16 and 256 characters."
            )

        # Format check: don't fail hard on mismatch, just warn so local/CI usage isn't blocked.
        if not self.API_KEY_RE.match(api_key):
            warnings.warn(
                "heygen_api_key does not match the expected pattern. The key will still be accepted, "
                "but please verify HEYGEN_API_KEY. Common HeyGen keys are base64-like and may include '=' padding."
            )

