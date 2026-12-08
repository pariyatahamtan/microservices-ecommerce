# Final Report (draft)

## Project overview
This project implements a microservice e-commerce demo with User, Product, Order, Payment and Notification services. Each service has its own persistence boundary and API.

## Design decisions
FastAPI was selected for concise REST APIs and generated OpenAPI documentation. PostgreSQL provides relational persistence with separate databases per service. Nginx acts as a simple gateway. RabbitMQ provides asynchronous order-paid notifications, while Order synchronously requests product details and payment processing. Docker Compose supports local reproducibility; Kubernetes manifests provide deployment examples. Prometheus/Grafana collect service metrics.

## Fault handling
REST calls use request timeouts and report unavailable dependencies as service errors. Payment failure is simulated through request parameters. Notification consumers reconnect after broker errors. This demo does not yet implement a production circuit breaker or automated retries for REST calls; these should be added with exponential backoff, idempotency, and a dead-letter queue.

## Testing
Payment unit tests cover successful and simulated-failure payment outcomes. Additional integration/load testing should be performed in a running Compose environment using k6 or JMeter and the actual results added before submission.

## Limitations and future work
Add inventory reservation/rollback, authorization checks on order ownership, real email/SMS provider, circuit breaker and retry policy, idempotency keys, schema migrations, secure secrets management, TLS, rate limiting, richer Grafana dashboard/alerts, Kubernetes ingress and autoscaling, and load-test evidence.
