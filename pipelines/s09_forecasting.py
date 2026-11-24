"""Pipeline contract for s09_forecasting."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s09_forecasting is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
