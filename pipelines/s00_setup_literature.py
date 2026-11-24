"""Pipeline contract for s00_setup_literature."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s00_setup_literature is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
