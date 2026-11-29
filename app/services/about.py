"""About page: the lamplighter build and the versions of what it runs with."""

import json
import logging
import platform
import re
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings

log = logging.getLogger(__name__)

REPOSITORY_URL = "https://github.com/michaelhuisman/lamplighter"
# The image's standard set (collections/requirements.yml in this repo, see the Dockerfile).
STANDARD_COLLECTIONS = Path("/usr/share/ansible/collections/ansible_collections")
_RELEASE = re.compile(r"\d+\.\d+\.\d+([.-]?\w+)*")


@dataclass(frozen=True)
class Collection:
    name: str
    version: str


@dataclass(frozen=True)
class About:
    version: str
    commit: str | None
    build_date: datetime | None
    python: str
    ansible_core: str
    ansible_runner: str
    postgres: str
    collections: list[Collection]

    @property
    def is_release(self) -> bool:
        return bool(_RELEASE.fullmatch(self.version))

    @property
    def release_url(self) -> str | None:
        return f"{REPOSITORY_URL}/releases/tag/v{self.version}" if self.is_release else None

    @property
    def commit_url(self) -> str | None:
        return f"{REPOSITORY_URL}/commit/{self.commit}" if self.commit else None

    @property
    def repository_url(self) -> str:
        return REPOSITORY_URL


def standard_collections(root: Path = STANDARD_COLLECTIONS) -> list[Collection]:
    """The collections in the image, from their MANIFEST.json (empty outside the image)."""
    found = []
    for manifest in sorted(root.glob("*/*/MANIFEST.json")):
        try:
            info = json.loads(manifest.read_text())["collection_info"]
            found.append(Collection(f"{info['namespace']}.{info['name']}", info["version"]))
        except (OSError, ValueError, KeyError, TypeError):
            log.warning("unreadable collection manifest", extra={"path": str(manifest)})
    return found


def build(session: Session, settings: Settings) -> About:
    return About(
        version=settings.build_version,
        commit=settings.build_commit,
        build_date=settings.build_date,
        python=platform.python_version(),
        ansible_core=version("ansible-core"),
        ansible_runner=version("ansible-runner"),
        # "18.7 (Debian 18.7-1.pgdg13+5)" -> "18.7"
        postgres=str(session.execute(text("SHOW server_version")).scalar_one()).split()[0],
        collections=standard_collections(),
    )
