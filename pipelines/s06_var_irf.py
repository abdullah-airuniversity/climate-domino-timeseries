"""Pipeline contract for s06_var_irf."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s06_var_irf is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
