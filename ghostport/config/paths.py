from __future__ import annotations

import logging
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("ghostport.config")

_LEGACY_NAMES = ("profiles.json", "profiles.dpapi", "settings.json", "known_hosts")


def _install_dir(exe_or_source_dir: Path | None) -> Path:
    if exe_or_source_dir is not None:
        return Path(exe_or_source_dir).resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def _appdata_root() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("APPDATA is not set; cannot resolve AppData path")
    return Path(appdata) / "Ghostport"


def _temp_dir() -> Path:
    temp = os.environ.get("TEMP") or os.environ.get("TMP")
    if temp:
        return Path(temp) / "Ghostport"
    return _appdata_root() / "tmp"


def _has_profiles(config_dir: Path) -> bool:
    return (config_dir / "profiles.dpapi").is_file() or (config_dir / "profiles.json").is_file()


def migrate_legacy_config(install_dir: Path, dest_root: Path) -> None:
    """Copy next-to-exe config into AppData once so a rebuild does not drop servers."""
    dest_config = dest_root / "config"
    if _has_profiles(dest_config):
        return
    src = install_dir / "config"
    if src.resolve() == dest_config.resolve() or not src.is_dir():
        return
    if not _has_profiles(src) and not (src / "settings.json").is_file():
        return
    dest_config.mkdir(parents=True, exist_ok=True)
    for name in _LEGACY_NAMES:
        source = src / name
        if source.is_file():
            shutil.copy2(source, dest_config / name)
    src_secrets = src / "secrets"
    if src_secrets.is_dir():
        dest_secrets = dest_config / "secrets"
        dest_secrets.mkdir(parents=True, exist_ok=True)
        for blob in src_secrets.glob("*.dpapi"):
            shutil.copy2(blob, dest_secrets / blob.name)
    log.info("Migrated saved servers from %s to %s", src, dest_config)


@dataclass(frozen=True)
class AppPaths:
    root: Path
    config_dir: Path
    logs_dir: Path
    keys_dir: Path
    secrets_dir: Path
    profiles_file: Path
    settings_file: Path
    known_hosts_file: Path
    temp_dir: Path
    is_portable: bool

    @staticmethod
    def resolve(exe_or_source_dir: Path | None = None) -> AppPaths:
        install_dir = _install_dir(exe_or_source_dir)
        root = _appdata_root()
        migrate_legacy_config(install_dir, root)
        config_dir = root / "config"
        return AppPaths(
            root=root,
            config_dir=config_dir,
            logs_dir=root / "logs",
            keys_dir=root / "keys",
            secrets_dir=config_dir / "secrets",
            profiles_file=config_dir / "profiles.dpapi",
            settings_file=config_dir / "settings.json",
            known_hosts_file=config_dir / "known_hosts",
            temp_dir=_temp_dir(),
            is_portable=False,
        )

    def ensure_dirs(self) -> None:
        for path in (
            self.config_dir,
            self.logs_dir,
            self.keys_dir,
            self.secrets_dir,
            self.temp_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
