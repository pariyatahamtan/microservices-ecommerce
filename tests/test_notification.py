
import json
import pytest
from fastapi.testclient import TestClient

from services.notification import app as notification_module


client = TestClient(notification_module.app)


@pytest.fixture(autouse=True)
def reset_last_event():
    notification_module.last_event = None
    yield
    notification_module.last_event = None


def test_notification_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["service"] == "notification"
    assert response.json()["last_notification"] is None


def test_notification_health_after_event():
    event = {
        "event": "order_paid",
        "order": {
            "id": 1,
            "user_id": 10,
            "product_id": 20,
            "quantity": 2,
            "total": 2000,
            "status": "paid"
        },
        "product_name": "Laptop"
    }

    notification_module.last_event = event

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["last_notification"] == event


def test_notification_consumer_callback(monkeypatch):
    received = {}

    class FakeChannel:
        def basic_ack(self, delivery_tag):
            received["ack"] = delivery_tag

    class FakeMethod:
        delivery_tag = 123

    body = json.dumps({
        "event": "order_paid",
        "order": {"id": 5},
        "product_name": "Phone"
    }).encode("utf-8")

    # Capture the callback registered by basic_consume
    class FakePikaChannel:
        def queue_declare(self, **kwargs):
            pass

        def basic_qos(self, **kwargs):
            pass

        def basic_consume(self, **kwargs):
            received["callback"] = kwargs["on_message_callback"]

        def start_consuming(self):
            pass

    class FakeConnection:
        def channel(self):
            return FakePikaChannel()

    class FakePika:
        class URLParameters:
            def __init__(self, url):
                self.url = url

        @staticmethod
        def BlockingConnection(parameters):
            return FakeConnection()

    import pika
    monkeypatch.setattr(pika, "BlockingConnection", FakePika.BlockingConnection)
    monkeypatch.setattr(pika, "URLParameters", FakePika.URLParameters)

    # Stop consume() after the first mocked connection
    def fake_start_consuming(self):
        received["callback"](
            FakeChannel(),
            FakeMethod(),
            None,
            body
        )
        raise KeyboardInterrupt

    monkeypatch.setattr(
        FakePikaChannel,
        "start_consuming",
        fake_start_consuming
    )

    with pytest.raises(KeyboardInterrupt):
        notification_module.consume()

    assert notification_module.last_event["event"] == "order_paid"
    assert notification_module.last_event["order"]["id"] == 5
    assert received["ack"] == 123
