from fastapi.testclient import TestClient
from services.payment.app import app
client=TestClient(app)
def test_payment_success():
 r=client.post("/payments",json={"order_id":100,"amount":12.5,"simulate_failure":False}); assert r.status_code==200; assert r.json()["success"] is True
def test_payment_failure_simulation():
 r=client.post("/payments",json={"order_id":101,"amount":12.5,"simulate_failure":True}); assert r.status_code==200; assert r.json()["success"] is False; assert r.json()["status"]=="failed"
