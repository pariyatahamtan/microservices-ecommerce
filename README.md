# Microservices E-Commerce Demo

Course assignment implementation: five independently deployed FastAPI services, independent PostgreSQL databases, REST communication, RabbitMQ events, Docker Compose, Kubernetes manifests, CI workflow, Prometheus/Grafana, and tests.

## Stack
- Python 3.12 / FastAPI / SQLAlchemy
- PostgreSQL (one DB per service)
- RabbitMQ (order-paid notifications)
- Nginx API gateway
- Docker Compose and Kubernetes
- Prometheus and Grafana

## Run locally
1. Install Docker Desktop / Docker Engine and Compose.
2. Copy `.env.example` to `.env` and change JWT_SECRET.
3. From project root run `docker compose up --build -d`.
4. Gateway base: http://localhost:8080. Swagger/OpenAPI docs are generated inside each service. For local access, use `docker compose port user 8000` and port-forward or temporarily add service ports to Compose; see `docs/api-contracts.md` for endpoint contracts.
5. Grafana: http://localhost:3000 (admin/admin); Prometheus: http://localhost:9090; RabbitMQ console: http://localhost:15672 (guest/guest).

## API quick test
Register: `POST http://localhost:8080/users/register` JSON `{"email":"demo@example.com","name":"Demo","password":"strongpass123"}`
Login: `POST /users/login`. Product create: `POST /products/` JSON `{"name":"Keyboard","description":"Mechanical","price":45,"stock":8}`. Create order: `POST /orders/` JSON `{"user_id":1,"product_id":1,"quantity":1}`; set `simulate_payment_failure:true` to test a declined payment.

## Kubernetes
`kubectl apply -f k8s/` (manifests are demo configurations; image build/push and cluster ingress setup are described in docs/deployment.md).

## Tests
Run tests in a Python 3.12 environment: `pip install -r services/payment/requirements.txt && pytest -q`.

## Caveats
This is an educational demo. Payment is simulated; notification consumer prints a notification event instead of sending real email/SMS. Configure secrets, TLS, stronger auth/authorization, rate limiting, inventory reservation, idempotency, DB migrations, and production ingress before real deployment.
