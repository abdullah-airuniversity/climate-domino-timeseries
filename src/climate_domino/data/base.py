"""Dataset source interface."""
from pathlib import Path
from typing import Protocol, TYPE_CHECKING
import pandas as pd
if TYPE_CHECKING:
    from climate_domino.config import Settings
class Loader(Protocol):
    dataset_id: str
    def download(self, settings: "Settings") -> Path: ...
    def parse(self, raw_path: Path) -> pd.DataFrame: ...
