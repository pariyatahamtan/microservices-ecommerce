
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from services.product.app import app, Base, db


# Create an isolated in-memory database for tests
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSession = sessionmaker(bind=engine)
Base.metadata.create_all(bind=engine)


def override_db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


app.dependency_overrides[db] = override_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_product_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "product"


def test_create_product():
    response = client.post(
        "/products",
        json={
            "name": "Laptop",
            "description": "Test laptop",
            "price": 1200,
            "stock": 10
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Laptop"
    assert response.json()["stock"] == 10


def test_list_and_search_products():
    client.post("/products", json={
        "name": "Laptop",
        "price": 1200,
        "stock": 10
    })
    client.post("/products", json={
        "name": "Phone",
        "price": 500,
        "stock": 20
    })

    response = client.get("/products")
    assert response.status_code == 200
    assert len(response.json()) == 2

    response = client.get("/products?search=lap")
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Laptop"


def test_get_product():
    created = client.post("/products", json={
        "name": "Laptop",
        "price": 1200,
        "stock": 10
    })

    product_id = created.json()["id"]
    response = client.get(f"/products/{product_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Laptop"


def test_update_product():
    created = client.post("/products", json={
        "name": "Laptop",
        "price": 1200,
        "stock": 10
    })

    product_id = created.json()["id"]
    response = client.put(
        f"/products/{product_id}",
        json={"price": 1000, "stock": 8}
    )

    assert response.status_code == 200
    assert response.json()["price"] == 1000
    assert response.json()["stock"] == 8


def test_delete_product():
    created = client.post("/products", json={
        "name": "Laptop",
        "price": 1200,
        "stock": 10
    })

    product_id = created.json()["id"]
    response = client.delete(f"/products/{product_id}")

    assert response.status_code == 204
    assert client.get(f"/products/{product_id}").status_code == 404


def test_deduct_stock():
    created = client.post("/products", json={
        "name": "Laptop",
        "price": 1200,
        "stock": 10
    })

    product_id = created.json()["id"]
    response = client.post(
        f"/products/{product_id}/deduct-stock",
        json={"quantity": 3}
    )

    assert response.status_code == 200
    assert response.json()["product"]["stock"] == 7


def test_deduct_insufficient_stock():
    created = client.post("/products", json={
        "name": "Laptop",
        "price": 1200,
        "stock": 2
    })

    product_id = created.json()["id"]
    response = client.post(
        f"/products/{product_id}/deduct-stock",
        json={"quantity": 5}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient stock"


def test_invalid_product_price():
    response = client.post("/products", json={
        "name": "Laptop",
        "price": -100,
        "stock": 10
    })

    assert response.status_code == 422
