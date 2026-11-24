"""Pipeline contract for s10_lunar."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s10_lunar is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
