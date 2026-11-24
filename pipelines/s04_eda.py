"""Pipeline contract for s04_eda."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s04_eda is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
