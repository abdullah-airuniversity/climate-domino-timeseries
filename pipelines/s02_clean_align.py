"""Pipeline contract for s02_clean_align."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s02_clean_align is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
