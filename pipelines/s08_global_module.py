"""Pipeline contract for s08_global_module."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s08_global_module is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
