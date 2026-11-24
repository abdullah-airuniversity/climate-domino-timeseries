"""Pipeline contract for s12_build_report."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s12_build_report is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
