"""Pipeline contract for s11_story_assets."""
INPUTS: tuple[str, ...] = ()
OUTPUTS: tuple[str, ...] = ()
def run(settings): raise NotImplementedError("s11_story_assets is gated until its prerequisite phases pass")
def check(settings) -> bool: return False
