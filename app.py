class BusinessError(Exception):
    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code
class Shop:
    def __init__(self, stock):
        self.available = dict(stock)
        self.active = {}
        self.used_ids = set()

    def reserve(self, reservation_id, sku, quantity):
        if reservation_id in self.used_ids:
            raise BusinessError(409, "duplicate_id")
        if sku not in self.available:
            raise BusinessError(404, "unknown_sku")
        if quantity < 1:
            raise BusinessError(422, "invalid_quantity")
        if quantity > self.available[sku]:
            raise BusinessError(409, "insufficient_stock")

        self.available[sku] -= quantity
        self.active[reservation_id] = (sku, quantity)
        self.used_ids.add(reservation_id)
        return reservation_id

    def cancel(self, reservation_id):
        if reservation_id not in self.active:
            raise BusinessError(404, "not_active")
        sku, quantity = self.active.pop(reservation_id)
        self.available[sku] += quantity

    def state(self):
        return {"available": dict(self.available), "active_ids": sorted(self.active)}
