from __future__ import annotations

from pathlib import Path

import pytest

from ghostport.config.paths import AppPaths


def test_always_uses_appdata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    appdata = tmp_path / "AppData"
    appdata.mkdir()
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("TEMP", str(tmp_path / "Temp"))
    (tmp_path / "portable.flag").write_text("", encoding="utf-8")
    paths = AppPaths.resolve(tmp_path)
    assert paths.is_portable is False
    assert paths.root == appdata / "Ghostport"
    assert paths.profiles_file == appdata / "Ghostport" / "config" / "profiles.dpapi"
    assert paths.temp_dir == tmp_path / "Temp" / "Ghostport"


def test_ensure_dirs_after_resolve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    appdata = tmp_path / "AppData"
    appdata.mkdir()
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("TEMP", str(tmp_path / "Temp"))
    paths = AppPaths.resolve(tmp_path / "install")
    paths.ensure_dirs()
    assert paths.config_dir.is_dir()
    assert paths.logs_dir.is_dir()
    assert paths.keys_dir.is_dir()
    assert paths.secrets_dir.is_dir()
    assert paths.temp_dir.is_dir()


def test_migrates_sidecar_profiles_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    appdata = tmp_path / "AppData"
    appdata.mkdir()
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("TEMP", str(tmp_path / "Temp"))
    install = tmp_path / "dist"
    config = install / "config"
    secrets = config / "secrets"
    secrets.mkdir(parents=True)
    (config / "profiles.json").write_text(
        '{"version": 1, "profiles": [{"id": "p1", "name": "QA", "host": "10.0.0.1", '
        '"port": 22, "username": "simtra", "auth_method": "password"}]}',
        encoding="utf-8",
    )
    (secrets / "gp-11111111-1111-1111-1111-111111111111.dpapi").write_bytes(b"blob")
    paths = AppPaths.resolve(install)
    assert (paths.config_dir / "profiles.json").is_file()
    assert (paths.secrets_dir / "gp-11111111-1111-1111-1111-111111111111.dpapi").is_file()
    (paths.config_dir / "profiles.json").write_text('{"version": 1, "profiles": []}', encoding="utf-8")
    again = AppPaths.resolve(install)
    assert again.config_dir.joinpath("profiles.json").read_text(encoding="utf-8").find("QA") == -1
