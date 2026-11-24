"""Stable result registry contract."""
from typing import Any, Literal
def register_result(result_id: str, kind: Literal["table", "figure", "scalar"], payload: Any, stage: str, params: dict, n: int | None, period: tuple[str, str]) -> None:
    if not result_id.startswith(("T-", "F-", "S-")): raise ValueError("Result IDs must begin with T-, F-, or S-")
    raise NotImplementedError("Registry persistence is implemented with the first results stage")
