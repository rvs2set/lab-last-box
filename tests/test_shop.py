import pytest

from app import BusinessError, Shop

@pytest.fixture
def shop():
    return Shop({"A": 5})

def test_reserve_decreases_stock(shop):
    assert shop.reserve("r1", "A", 5) == "r1"
    assert shop.state() == {"available": {"A": 0}, "active_ids": ["r1"]}


def test_duplicate_id(shop):
    shop.reserve("r1", "A", 1)
    with pytest.raises(BusinessError) as err:
        shop.reserve("r1", "A", 1)
    assert (err.value.status, err.value.code) == (409, "duplicate_id")
import pytest

from app import BusinessError, Shop


@pytest.fixture
def shop():
    return Shop({"A": 5})


def test_reserve_decreases_stock(shop):
    assert shop.reserve("r1", "A", 5) == "r1"
    assert shop.state() == {"available": {"A": 0}, "active_ids": ["r1"]}


def test_reserve_duplicate_id(shop):
    shop.reserve("r1", "A", 1)
    with pytest.raises(BusinessError) as err:
        shop.reserve("r1", "A", 1)
    assert (err.value.status, err.value.code) == (409, "duplicate_id")


def test_cancel_restores_stock(shop):
    shop.reserve("r1", "A", 3)
    shop.cancel("r1")
    assert shop.state() == {"available": {"A": 5}, "active_ids": []}


def test_reserve_unknown_sku(shop):
    with pytest.raises(BusinessError) as err:
        shop.reserve("r1", "UNKNOWN", 1)
    assert (err.value.status, err.value.code) == (404, "unknown_sku")


@pytest.mark.parametrize("bad_qty", [0, -2])
def test_reserve_invalid_quantity(shop, bad_qty):
    with pytest.raises(BusinessError) as err:
        shop.reserve("r1", "A", bad_qty)
    assert (err.value.status, err.value.code) == (422, "invalid_quantity")


def test_reserve_insufficient_stock(shop):
    with pytest.raises(BusinessError) as err:
        shop.reserve("r1", "A", 6)
    assert (err.value.status, err.value.code) == (409, "insufficient_stock")


def test_cancel_not_active_and_double_cancel(shop):
    with pytest.raises(BusinessError) as err:
        shop.cancel("missing")
    assert (err.value.status, err.value.code) == (404, "not_active")

    shop.reserve("r1", "A", 2)
    shop.cancel("r1")
    with pytest.raises(BusinessError) as err2:
        shop.cancel("r1")
    assert (err2.value.status, err2.value.code) == (404, "not_active")


def test_id_stays_used_after_cancel(shop):
    shop.reserve("r1", "A", 2)
    shop.cancel("r1")
    with pytest.raises(BusinessError) as err:
        shop.reserve("r1", "A", 1)
    assert (err.value.status, err.value.code) == (409, "duplicate_id")


def test_id_remains_free_after_rejected_reserve(shop):
    with pytest.raises(BusinessError):
        shop.reserve("r1", "A", 99)
    assert shop.reserve("r1", "A", 1) == "r1"
    assert shop.state() == {"available": {"A": 4}, "active_ids": ["r1"]}


def test_validation_order_and_state_unchanged(shop):
    shop.reserve("r1", "A", 2)
    before = shop.state()

    with pytest.raises(BusinessError) as err1:
        shop.reserve("r1", "UNKNOWN", 0)
    assert (err1.value.status, err1.value.code) == (409, "duplicate_id")

    with pytest.raises(BusinessError) as err2:
        shop.reserve("r2", "UNKNOWN", 0)
    assert (err2.value.status, err2.value.code) == (404, "unknown_sku")

    with pytest.raises(BusinessError) as err3:
        shop.reserve("r2", "A", 0)
    assert (err3.value.status, err3.value.code) == (422, "invalid_quantity")

    assert shop.state() == before