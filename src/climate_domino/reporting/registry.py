"""Pure result-record constructor; pipeline stages own registry-file I/O."""
from __future__ import annotations
from typing import Any, Literal

ResultKind = Literal["table", "figure", "scalar"]

def register_result(
    result_id: str,
    kind: ResultKind,
    payload: Any,
    stage: str,
    params: dict[str, Any],
    n: int | None,
    period: tuple[str, str],
) -> dict[str, Any]:
    """Build one serializable registry record without performing file I/O."""
    if not result_id.startswith(("T-", "F-", "S-")):
        raise ValueError("Result IDs must begin with T-, F-, or S-")
    if kind not in {"table", "figure", "scalar"}:
        raise ValueError(f"Unsupported registry kind: {kind}")
    return {
        "id": result_id,
        "kind": kind,
        "payload": str(payload),
        "stage": stage,
        "params": params,
        "n": n,
        "period": {"start": period[0], "end": period[1]},
    }
