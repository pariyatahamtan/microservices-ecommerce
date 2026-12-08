# Architecture and Design

## Microservices

The project consists of five independent FastAPI microservices:

- **User Service:** User registration, login, JWT authentication, and profile management. Uses PostgreSQL.
- **Product Service:** Product creation, listing, searching, updating, deletion, and stock management. Uses PostgreSQL.
- **Order Service:** Order creation, retrieval, updates, and coordination of product and payment operations. Uses PostgreSQL.
- **Payment Service:** Simulates successful and failed payments and stores payment records in PostgreSQL.
- **Notification Service:** Consumes asynchronous order events from RabbitMQ and logs demo notification events. A PostgreSQL database is provisioned but is not used for event storage.

## Communication

- **Synchronous communication:** Order communicates with Product and Payment using REST APIs.
- **Asynchronous communication:** Order publishes successful-order events to the durable RabbitMQ queue `order_notifications`. Notification consumes these events.
- **Fault tolerance:** Order implements request retries and a Circuit Breaker for payment requests.

## Infrastructure

- **API Gateway:** Nginx routes incoming requests to the appropriate services.
- **Containerization:** Dockerfiles and Docker Compose support local deployment.
- **Orchestration:** Kubernetes manifests deploy the services and infrastructure components.
- **Ingress:** Nginx Ingress provides external access to the application.
- **Monitoring:** Prometheus collects metrics, Grafana provides dashboards and alert rules, and cAdvisor provides container metrics.
- **CI/CD:** GitHub Actions runs tests and builds and publishes five service images to GitHub Container Registry (GHCR).

## Database Design

Each business service has its own PostgreSQL database to maintain service-level data ownership. Notification has a provisioned database, but event data is currently handled through application logs rather than persistent database records.

## Limitations

The Circuit Breaker uses in-memory state and is suitable for this demonstration, not distributed production deployments. Payment idempotency, inventory rollback, and real email/SMS delivery are not implemented..
