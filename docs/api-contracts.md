# API Contracts

All services expose health and metrics endpoints. FastAPI generates OpenAPI documentation for each service.

## 1. User Service

Base path: `/users`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/register` | Register a new user |
| POST | `/login` | Authenticate and receive a JWT |
| GET | `/profile` | Retrieve the authenticated user's profile |
| PUT | `/profile` | Update the authenticated user's profile |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

## 2. Product Service

Base path: `/products`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/products` | Create a product |
| GET | `/products` | List and search products |
| GET | `/products/{id}` | Retrieve a product |
| PUT | `/products/{id}` | Update a product |
| DELETE | `/products/{id}` | Delete a product |
| POST | `/products/{id}/deduct-stock` | Deduct product stock |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

## 3. Order Service

Base path: `/orders`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/orders` | Create an order and initiate payment |
| GET | `/orders` | List orders, optionally filtered by user |
| GET | `/orders/{id}` | Retrieve an order |
| PATCH | `/orders/{id}` | Update order details |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

Order creation accepts `user_id`, `product_id`, `quantity`, and optional `simulate_payment_failure`.

Order updates currently modify the `detail` field only.

## 4. Payment Service

Base path: `/payments`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/payments` | Process a simulated payment |
| GET | `/payments/{payment_ref}` | Retrieve payment information |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

Payment creation accepts `order_id`, `amount`, and optional `simulate_failure`.

## 5. Notification Service

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

The service consumes successful-order events from the durable RabbitMQ queue `order_notifications` and logs demo notification events.

## API Documentation

Each service provides generated OpenAPI documentation. The Kubernetes deployment exposes the following documentation paths through the gateway:

- `/docs/user`
- `/docs/product`
- `/docs/order`
- `/docs/payment`
- `/docs/notification`

OpenAPI JSON endpoints:

- `/openapi/user.json`
- `/openapi/product.json`
- `/openapi/order.json`
- `/openapi/payment.json`
- `/openapi/notification.json`