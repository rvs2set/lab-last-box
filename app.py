import json
import os
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt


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


DEFAULT_CONFIG = Path(__file__).parent / "examples" / "config.json"
class ReservationIn(BaseModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]+$")
    sku: str
    quantity: StrictInt


def load_stock(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["stock"]


def create_app(config_path=None):
    path = config_path or os.environ.get("APP_CONFIG") or DEFAULT_CONFIG
    shop = Shop(load_stock(path))
    application = FastAPI(title="Последняя коробка")

    @application.exception_handler(BusinessError)
    async def business_error_handler(_request, exc):
        return JSONResponse(status_code=exc.status, content={"detail": exc.code})

    @application.post("/reservations", status_code=201)
    def create_reservation(body: ReservationIn):
        return {"id": shop.reserve(body.id, body.sku, body.quantity)}

    @application.delete("/reservations/{reservation_id}", status_code=204)
    def cancel_reservation(reservation_id: str):
        shop.cancel(reservation_id)
        return Response(status_code=204)

    @application.get("/state")
    def get_state():
        return shop.state()

    return application


app = create_app()
unused_var = 123
