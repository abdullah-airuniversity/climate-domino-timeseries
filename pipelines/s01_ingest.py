"""Phase 1 GPCC v2025 regional rainfall acquisition stage."""
from __future__ import annotations

from pathlib import Path

from climate_domino.data.sources.gpcc import (
    download_gpcc_archive,
    gpcc_package_specs,
    verify_gpcc_md5,
)

INPUTS: tuple[str, ...] = ("data/raw/NaturalEarth-10m-admin1-states-provinces.zip",)
OUTPUTS: tuple[str, ...] = ("data/raw/gpcc_v2025",)


def run(settings) -> None:
    """Acquire and MD5-verify all configured GPCC v2025 0.5-degree archives."""
    dataset = settings.datasets["gpcc_v2025"]
    output_directory = settings.root / dataset["raw_directory"]
    download_gpcc_archive(dataset, output_directory)


def check(settings) -> bool:
    """Return whether every configured GPCC v2025 archive and MD5 sidecar is present and valid."""
    dataset = settings.datasets["gpcc_v2025"]
    directory = settings.root / dataset["raw_directory"]
    for nc_name, md5_name, _ in gpcc_package_specs(dataset):
        nc_path = directory / nc_name
        md5_path = directory / md5_name
        if not (nc_path.is_file() and md5_path.is_file()):
            return False
        try:
            verify_gpcc_md5(nc_path, md5_path)
        except ValueError:
            return False
    return True
