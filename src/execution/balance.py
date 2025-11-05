class BalanceBook:
    def __init__(self):
        self.free = {}
        self.locked = {}

    def set(self, asset, free, locked=0.0):
        self.free[asset] = float(free)
        self.locked[asset] = float(locked)

    def get(self, asset):
        return self.free.get(asset, 0.0)

    def lock(self, asset, amt):
        if self.free.get(asset, 0.0) >= amt:
            self.free[asset] -= amt
            self.locked[asset] += amt

    def release(self, asset, amt):
        if self.locked.get(asset, 0.0) >= amt:
            self.locked[asset] -= amt
            self.free[asset] += amt
