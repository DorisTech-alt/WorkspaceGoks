"""Credential-aware environment filtering for approved project subprocesses."""
from __future__ import annotations

import os
import re
from collections.abc import Mapping


_SECRET_NAME = re.compile(
    r"(?:^|_)(?:API_KEY|ACCESS_TOKEN|REFRESH_TOKEN|TOKEN|SECRET|PASSWORD|PASSWD|"
    r"PRIVATE_KEY|CREDENTIAL|CREDENTIALS|CLIENT_SECRET|CLIENT_ID_SECRET)(?:_|$)",
    re.IGNORECASE,
)
_EXACT_SECRET_NAMES = {
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "GOKS_GITHUB_TOKEN",
    "GOKS_GITLAB_TOKEN",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "GOOGLE_CLOUD_KEYFILE_JSON",
    "AZURE_CLIENT_SECRET",
    "AZURE_CLIENT_CERTIFICATE_PATH",
}


def sanitized_environment(source: Mapping[str, str] | None = None) -> tuple[dict[str, str], int]:
    """Copy the current environment while withholding conventional credential variables.

    This is a leak-reduction measure, not a filesystem or network sandbox. Project
    processes can still access credentials through files, OS identity and other means.
    """
    values = os.environ if source is None else source
    clean: dict[str, str] = {}
    withheld = 0
    for name, value in values.items():
        upper = str(name).upper()
        if upper in _EXACT_SECRET_NAMES or _SECRET_NAME.search(upper):
            withheld += 1
            continue
        clean[str(name)] = str(value)
    return clean, withheld
