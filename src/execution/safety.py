import time


class Safety:
    def __init__(self, cooldown_ms=1500):
        self.cooldown_ms = cooldown_ms
        self.last_ts = 0

    def can_trade(self):
        return (time.time() * 1000 - self.last_ts) > self.cooldown_ms

    def mark(self):
        self.last_ts = time.time() * 1000
