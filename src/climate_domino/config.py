"""Typed project settings loaded from YAML."""
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml
@dataclass(frozen=True)
class Settings:
    root: Path
    paths: dict[str, str]
    dates: dict[str, str]
    random_seed: int
    climatology_base: tuple[int, int]
    def path(self, key: str) -> Path:
        if key not in self.paths: raise KeyError(f"Unknown configured path: {key}")
        return self.root / self.paths[key]
def load_settings(root: Path | str = ".") -> Settings:
    root = Path(root).resolve()
    raw: dict[str, Any] = yaml.safe_load((root / "configs/settings.yaml").read_text(encoding="utf-8"))
    cfg = Settings(root, raw["paths"], raw["dates"], int(raw["random_seed"]), tuple(raw["climatology_base"]))
    if cfg.climatology_base[0] > cfg.climatology_base[1]: raise ValueError("Invalid climatology period")
    return cfg
