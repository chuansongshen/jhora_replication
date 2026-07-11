#!/usr/bin/env python3
"""安装正式验收需要的 Swiss Ephemeris 行星/月球数据文件。"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import shutil
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("install_ephemeris")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = PROJECT_ROOT / "配置" / "ephe"
DE431_COMMIT = "b51a083390bf3cdc93a6ba466cbc83b846c4cfc4"


class EphemerisInstallError(RuntimeError):
    """星历下载、复制或完整性校验失败。"""


@dataclass(frozen=True)
class EphemerisFile:
    name: str
    url: str
    size: int
    sha256: str


EPHEMERIS_FILES = (
    EphemerisFile(
        name="sepl_18.se1",
        url=(
            "https://raw.githubusercontent.com/aloistr/swisseph/"
            f"{DE431_COMMIT}/ephe/sepl_18.se1"
        ),
        size=484_055,
        sha256="0b7e416e3c1be9e6a0dd1d711dae7f7685793a0e7df13f76363a493dc27b6ea1",
    ),
    EphemerisFile(
        name="semo_18.se1",
        url=(
            "https://raw.githubusercontent.com/aloistr/swisseph/"
            f"{DE431_COMMIT}/ephe/semo_18.se1"
        ),
        size=1_304_771,
        sha256="ecfa54dbf5bc0b5a9bc3e04ed28629a821e98625eacae38f4070593bba0e2980",
    ),
)


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                hasher.update(chunk)
    except OSError as exc:
        raise EphemerisInstallError(f"无法读取星历文件: {path}") from exc
    return hasher.hexdigest()


def _validate(path: Path, spec: EphemerisFile) -> None:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise EphemerisInstallError(f"找不到星历文件: {path}") from exc
    digest = _digest(path)
    if size != spec.size or digest != spec.sha256:
        raise EphemerisInstallError(
            f"{spec.name} 完整性校验失败: size={size}, sha256={digest}"
        )


def _install_file(source: Path, target: Path, spec: EphemerisFile) -> None:
    _validate(source, spec)
    temporary = target / f".{spec.name}.tmp"
    destination = target / spec.name
    try:
        shutil.copyfile(source, temporary)
        _validate(temporary, spec)
        os.replace(temporary, destination)
    except (OSError, EphemerisInstallError) as exc:
        temporary.unlink(missing_ok=True)
        if isinstance(exc, EphemerisInstallError):
            raise
        raise EphemerisInstallError(f"安装 {spec.name} 失败") from exc


def install_from_directory(source: Path, target: Path) -> None:
    """从离线目录校验并原子安装全部固定文件。"""
    source = Path(source).expanduser().resolve()
    target = Path(target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    for spec in EPHEMERIS_FILES:
        _install_file(source / spec.name, target, spec)
        logger.info("已安装并验证 %s", target / spec.name)


def _download(spec: EphemerisFile, destination: Path) -> None:
    request = urllib.request.Request(
        spec.url,
        headers={"User-Agent": "jhora-replication-ephemeris-installer/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with destination.open("wb") as stream:
                shutil.copyfileobj(response, stream)
    except (OSError, urllib.error.URLError) as exc:
        destination.unlink(missing_ok=True)
        raise EphemerisInstallError(f"下载 {spec.name} 失败: {exc}") from exc


def install_from_network(target: Path) -> None:
    """从固定官方版本下载、校验并原子安装。"""
    target = Path(target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    for spec in EPHEMERIS_FILES:
        download = target / f".{spec.name}.download"
        try:
            _download(spec, download)
            _install_file(download, target, spec)
            logger.info("已下载并验证 %s", target / spec.name)
        finally:
            download.unlink(missing_ok=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        type=Path,
        default=DEFAULT_TARGET,
        help=f"安装目录（默认: {DEFAULT_TARGET}）",
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        help="从已有离线目录复制；省略时从固定官方地址下载",
    )
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()
    try:
        if args.source_dir is not None:
            install_from_directory(args.source_dir, args.target)
        else:
            install_from_network(args.target)
    except EphemerisInstallError as exc:
        logger.error("%s", exc)
        return 1
    logger.info(
        "安装完成。Swiss Ephemeris 采用 AGPL/商业双重授权，请按使用场景核对许可。"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
