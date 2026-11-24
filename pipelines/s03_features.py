"""Pipeline contract for s03_features."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s03_features is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
