"""Pipeline contract for s01_ingest."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s01_ingest is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
