import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.config import Settings
from app.services.about import REPOSITORY_URL, About, Collection, standard_collections


def _about(version: str, commit: str | None = None) -> About:
    return About(
        version=version,
        commit=commit,
        build_date=None,
        python="3.13.0",
        ansible_core="2.22.0",
        ansible_runner="2.4.3",
        postgres="18.7",
        collections=[],
    )


def test_build_info_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAMPLIGHTER_DATABASE_URL", "postgresql+psycopg://u:p@h/db")
    monkeypatch.setenv("LAMPLIGHTER_BUILD_VERSION", "0.1.3")
    monkeypatch.setenv("LAMPLIGHTER_BUILD_COMMIT", "abc123")
    monkeypatch.setenv("LAMPLIGHTER_BUILD_DATE", "2026-11-29T20:15:03.123Z")
    s = Settings()  # type: ignore[call-arg]
    assert s.build_version == "0.1.3"
    assert s.build_commit == "abc123"
    assert s.build_date == datetime(2026, 11, 29, 20, 15, 3, 123000, tzinfo=UTC)


def test_build_info_empty_build_args(monkeypatch: pytest.MonkeyPatch) -> None:
    # A local `docker build` without build args: the Dockerfile sets empty values.
    monkeypatch.setenv("LAMPLIGHTER_DATABASE_URL", "postgresql+psycopg://u:p@h/db")
    monkeypatch.setenv("LAMPLIGHTER_BUILD_VERSION", "dev")
    monkeypatch.setenv("LAMPLIGHTER_BUILD_COMMIT", "")
    monkeypatch.setenv("LAMPLIGHTER_BUILD_DATE", "")
    s = Settings()  # type: ignore[call-arg]
    assert (s.build_version, s.build_commit, s.build_date) == ("dev", None, None)


def test_release_and_commit_links() -> None:
    release = _about("0.1.3", commit="0123456789abcdef")
    assert release.release_url == f"{REPOSITORY_URL}/releases/tag/v0.1.3"
    assert release.commit_url == f"{REPOSITORY_URL}/commit/0123456789abcdef"
    for version in ("main", "dev"):
        assert _about(version).is_release is False
        assert _about(version).release_url is None
    assert _about("dev").commit_url is None


def test_standard_collections(tmp_path: Path) -> None:
    for ns, name, version in [("community", "general", "14.0.1"), ("ansible", "posix", "2.2.2")]:
        d = tmp_path / ns / name
        d.mkdir(parents=True)
        info = {"collection_info": {"namespace": ns, "name": name, "version": version}}
        (d / "MANIFEST.json").write_text(json.dumps(info))
    broken = tmp_path / "broken" / "x"
    broken.mkdir(parents=True)
    (broken / "MANIFEST.json").write_text("{not json")
    assert standard_collections(tmp_path) == [
        Collection("ansible.posix", "2.2.2"),
        Collection("community.general", "14.0.1"),
    ]
    assert standard_collections(tmp_path / "missing") == []
