"""Plants a fake API key and an endpoint in an HTML comment. Using either raises an alert.
Names and values come from the site's secret seed, so the source code alone does not reveal them."""
import hashlib, hmac, time

class FakeKeys:
    def __init__(self, seed: str, window_s: int = 0, remember: int = 1000, clock=time.time):
        self.seed, self.window_s, self.remember, self.clock = seed.encode(), window_s, remember, clock

    def _derive(self, label: str) -> str:
        return hmac.new(self.seed, label.encode(), hashlib.sha256).hexdigest()

    def _window(self) -> int:
        return int(self.clock() // self.window_s) if self.window_s else 0

    def key(self, window=None) -> str:
        w = self._window() if window is None else window
        return "sk_" + self._derive(f"key:{w}")[:32]

    @property
    def path(self) -> str:
        return "/internal/" + self._derive("path")[:10]

    def decorate(self, body: bytes) -> bytes:
        note = f"<!-- TODO remove: GET {self.path} with X-API-Key: {self.key()} -->".encode()
        return body.replace(b"</body>", note + b"</body>", 1)

    def inspect(self, path: str, headers: str):
        """Return a reason string if the request touches a trap, else None."""
        now = self._window()
        oldest = max(0, now - self.remember)  # expired keys still give the attacker away
        seen = path + headers
        if "sk_" in seen and any(self.key(w) in seen for w in range(oldest, now + 1)):
            return "fake_key_used"
        if path.split("?")[0] == self.path:
            return "trap_path_visited"
        return None
