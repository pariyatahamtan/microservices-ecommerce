# Architecture and design

- API gateway: Nginx routes HTTP paths to service APIs.
- User: JWT authentication and user profile, PostgreSQL.
- Product: CRUD/search, PostgreSQL.
- Order: order records and orchestration, REST calls to Product and Payment, PostgreSQL.
- Payment: simulated payment decisions and history, PostgreSQL.
- Notification: RabbitMQ consumer, logs a demo notification event; PostgreSQL is provisioned but not used for event storage in this version.
- Observability: Prometheus scrapes FastAPI metrics; Grafana uses Prometheus datasource.

Order-to-Product and Order-to-Payment use synchronous REST with timeouts. Order-to-Notification is asynchronous via RabbitMQ. Failures are handled by bounded request timeouts, HTTP error responses, and RabbitMQ consumer reconnect loop. A full production circuit breaker, exponential backoff and inventory consistency workflow are future enhancements.
