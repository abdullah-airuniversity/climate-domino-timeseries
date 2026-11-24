"""Pipeline contract for s05_stationarity_lag_granger."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s05_stationarity_lag_granger is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
