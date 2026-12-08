
import pytest
import requests
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from services.order import app as order_module


# Isolated in-memory database
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSession = sessionmaker(bind=engine)
order_module.Base.metadata.create_all(bind=engine)
order_module.Session = TestingSession

client = TestClient(order_module.app)


@pytest.fixture(autouse=True)
def reset_database():
    order_module.Base.metadata.drop_all(bind=engine)
    order_module.Base.metadata.create_all(bind=engine)

    order_module.cb_failures = 0
    order_module.cb_state = "CLOSED"
    order_module.cb_opened_at = 0

    yield


def mock_response(status_code, data):
    class Response:
        def __init__(self):
            self.status_code = status_code

        def json(self):
            return data

    return Response()


def mock_product(monkeypatch, stock=10):
    product = {
        "id": 1,
        "name": "Laptop",
        "price": 1000,
        "stock": stock,
        "active": True
    }

    monkeypatch.setattr(
        order_module.requests,
        "get",
        lambda *args, **kwargs: mock_response(200, product)
    )


def test_order_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["service"] == "order"


def test_create_order_success(monkeypatch):
    mock_product(monkeypatch)

    monkeypatch.setattr(
        order_module,
        "payment_request_with_circuit_breaker",
        lambda *args, **kwargs: mock_response(
            200,
            {"success": True, "payment_id": "pay-100"}
        )
    )

    monkeypatch.setattr(
        order_module.requests,
        "post",
        lambda *args, **kwargs: mock_response(200, {})
    )

    published_events = []
    monkeypatch.setattr(
        order_module,
        "publish",
        lambda event: published_events.append(event) or True
    )

    response = client.post(
        "/orders",
        json={
            "user_id": 1,
            "product_id": 1,
            "quantity": 2
        }
    )

    assert response.status_code == 201
    assert response.json()["total"] == 2000
    assert response.json()["status"] == "paid"
    assert response.json()["payment_id"] == "pay-100"
    assert len(published_events) == 1
    assert published_events[0]["event"] == "order_paid"


def test_create_order_payment_failure(monkeypatch):
    mock_product(monkeypatch)

    monkeypatch.setattr(
        order_module,
        "payment_request_with_circuit_breaker",
        lambda *args, **kwargs: mock_response(
            200,
            {"success": False, "payment_id": "pay-failed"}
        )
    )

    response = client.post(
        "/orders",
        json={
            "user_id": 1,
            "product_id": 1,
            "quantity": 1,
            "simulate_payment_failure": True
        }
    )

    assert response.status_code == 201
    assert response.json()["status"] == "payment_failed"


def test_product_service_unavailable(monkeypatch):
    def failed_request(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(
        order_module.requests,
        "get",
        failed_request
    )

    response = client.post(
        "/orders",
        json={"user_id": 1, "product_id": 1, "quantity": 1}
    )

    assert response.status_code == 503


def test_product_not_found(monkeypatch):
    monkeypatch.setattr(
        order_module.requests,
        "get",
        lambda *args, **kwargs: mock_response(404, {})
    )

    response = client.post(
        "/orders",
        json={"user_id": 1, "product_id": 99, "quantity": 1}
    )

    assert response.status_code == 404


def test_insufficient_stock(monkeypatch):
    mock_product(monkeypatch, stock=1)

    response = client.post(
        "/orders",
        json={"user_id": 1, "product_id": 1, "quantity": 2}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient stock"


def test_payment_service_unavailable(monkeypatch):
    mock_product(monkeypatch)

    def failed_payment(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(
        order_module,
        "payment_request_with_circuit_breaker",
        failed_payment
    )

    response = client.post(
        "/orders",
        json={"user_id": 1, "product_id": 1, "quantity": 1}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Payment service unavailable"


def test_list_orders(monkeypatch):
    mock_product(monkeypatch)

    monkeypatch.setattr(
        order_module,
        "payment_request_with_circuit_breaker",
        lambda *args, **kwargs: mock_response(
            200,
            {"success": False, "payment_id": "pay-1"}
        )
    )

    client.post(
        "/orders",
        json={"user_id": 1, "product_id": 1, "quantity": 1}
    )

    client.post(
        "/orders",
        json={"user_id": 2, "product_id": 1, "quantity": 1}
    )

    all_orders = client.get("/orders")
    user_orders = client.get("/orders?user_id=1")

    assert len(all_orders.json()) == 2
    assert len(user_orders.json()) == 1
    assert user_orders.json()[0]["user_id"] == 1


def test_get_order_not_found():
    response = client.get("/orders/999")

    assert response.status_code == 404


def test_retry_success(monkeypatch):
    attempts = {"count": 0}

    def unstable_request(*args, **kwargs):
        attempts["count"] += 1

        if attempts["count"] < 3:
            raise requests.ConnectionError()

        return mock_response(200, {"success": True})

    monkeypatch.setattr(
        order_module.requests,
        "request",
        unstable_request
    )

    monkeypatch.setattr(order_module.time, "sleep", lambda delay: None)

    response = order_module.request_with_retry(
        "POST",
        "http://test/payment",
        retries=3
    )

    assert response.status_code == 200
    assert attempts["count"] == 3


def test_circuit_breaker_opens_after_failures(monkeypatch):
    def failed_request(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(
        order_module,
        "request_with_retry",
        failed_request
    )

    for _ in range(order_module.CB_FAILURE_THRESHOLD):
        with pytest.raises(requests.ConnectionError):
            order_module.payment_request_with_circuit_breaker(
                "POST",
                "http://test/payment"
            )

    assert order_module.cb_state == "OPEN"

    with pytest.raises(requests.ConnectionError):
        order_module.payment_request_with_circuit_breaker(
            "POST",
            "http://test/payment"
        )
def test_update_order_detail():
    s = order_module.Session()
    order = order_module.Order(
        user_id=1,
        product_id=1,
        quantity=2,
        total=200,
        status="paid"
    )
    s.add(order)
    s.commit()
    order_id = order.id
    s.close()

    response = client.patch(
        f"/orders/{order_id}",
        json={"detail": "Deliver after 5 PM"}
    )

    assert response.status_code == 200
    assert response.json()["detail"] == "Deliver after 5 PM"
    assert response.json()["status"] == "paid"


def test_update_order_not_found():
    response = client.patch(
        "/orders/9999",
        json={"detail": "Test"}
    )

    assert response.status_code == 404