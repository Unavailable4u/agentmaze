LAYERS = ["fake_keys", "fake_wins", "context_overload", "loops", "endless_targets", "prompt_injection"]
BUILT = {"fake_keys"}
ROTATION = {"off": 0, "slow": 3600, "fast": 60}  # seconds; starting guesses, to be tuned

def require_built(layers):
    missing = [name for name in layers if name not in BUILT]
    if missing:  # never let an unbuilt layer produce "results"
        raise NotImplementedError("layers not built yet: " + ", ".join(missing))
