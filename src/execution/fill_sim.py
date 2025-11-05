class FillSim:
    def __init__(self):
        pass

    async def execute(self, order):
        # pretend always filled at price requested
        return {"filled": order["amount"], "price": order["price"]}
