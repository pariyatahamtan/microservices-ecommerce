# API Contracts (summary)

## User Service (prefix `/users`)
- `POST /register` `{email,name,password}`
- `POST /login` `{email,password}` -> JWT bearer
- `GET /profile` (Bearer token)
- `PUT /profile` (Bearer token) `{name}`

## Product Service (`/products`)
- `POST /products` create `{name,description,price,stock,active}`
- `GET /products?search=` list/search
- `GET /products/{id}`
- `PUT /products/{id}` partial update
- `DELETE /products/{id}` soft-delete

## Order Service (`/orders`)
- `POST /orders` `{user_id,product_id,quantity,simulate_payment_failure}`
- `GET /orders?user_id=` list
- `GET /orders/{id}` details

## Payment Service (`/payments`)
- `POST /payments` `{order_id,amount,simulate_failure}`
- `GET /payments/{payment_ref}`

## Notification Service
- `GET /health`; consumes durable RabbitMQ `order_notifications` queue.

Every service exposes `/health` and `/metrics`, and FastAPI OpenAPI `/docs` and `/openapi.json`.
