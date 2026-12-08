# Final Project Report: E-Commerce Microservice Architecture

## 1. Project Overview

This project implements a containerized e-commerce application using a microservice architecture. It consists of five independent services: User, Product, Order, Payment, and Notification.

Each business service has its own database, which supports independent data ownership and reduces direct dependencies between services.

The application uses FastAPI for REST APIs, PostgreSQL for persistence, RabbitMQ for asynchronous communication, Docker for containerization, and Kubernetes for orchestration.

## 2. Architecture and Technologies

The Nginx API Gateway routes incoming requests to the appropriate microservice.

- **User Service:** Registration, login, JWT authentication, and profile management.
- **Product Service:** Product creation, listing, searching, updating, deletion, and stock management.
- **Order Service:** Order creation, retrieval, and detail updates. It coordinates product and payment operations.
- **Payment Service:** Simulates successful and failed payment transactions.
- **Notification Service:** Consumes successful-order events from RabbitMQ and logs demo notification events.

Order communicates synchronously with Product and Payment through REST APIs. Successful order events are published asynchronously to RabbitMQ and consumed by Notification.

Prometheus collects metrics, Grafana provides monitoring dashboards and alert rules, and cAdvisor provides container metrics.

## 3. Fault Tolerance

The Order Service implements request retries and a Circuit Breaker for payment requests. The Circuit Breaker uses CLOSED, OPEN, and HALF_OPEN states to control requests when the Payment Service becomes unavailable.

Request timeouts and HTTP error responses are also used to handle service failures.

The Circuit Breaker is implemented in memory and is intended for this demonstration rather than distributed production environments.

## 4. Containerization and Orchestration

Dockerfiles and Docker Compose support local execution of the application.

Kubernetes manifests deploy the microservices, databases, RabbitMQ, API Gateway, Prometheus, Grafana, and cAdvisor.

The application was deployed and tested locally using Minikube. Nginx Ingress provides external access to the application through the `ecommerce.local` host.

## 5. CI/CD

A GitHub Actions workflow automates Python compilation and test execution. After successful tests on pushes to the main branch, it builds and publishes Docker images for all five services to GitHub Container Registry (GHCR).

Kubernetes deployment is currently performed manually.

## 6. Testing and Results

Automated tests cover the main functionality of the services, including:

- User and product operations.
- Order creation and retrieval.
- Successful and failed payment scenarios.
- Retry and Circuit Breaker behavior.
- Notification service behavior.
- Order detail updates and handling of missing orders.

The complete automated test suite passed **27 tests**.

An end-to-end Kubernetes test verified successful order processing, stock deduction, notification event consumption, and failed payment handling.

A k6 load test was performed against the User Service health endpoint through the Kubernetes Ingress.

Results:

- Total requests: 915
- Test duration: 2 minutes
- Maximum virtual users: 10
- Average response time: approximately 4.4 ms
- 95th percentile response time: approximately 6.63 ms
- Failed requests: 0%
- Checks passed: 100%

These load-test results apply only to the tested User Service health endpoint, not the entire application.

## 7. Limitations and Future Improvements

The Notification Service currently logs demo notification events instead of sending real emails or SMS messages.

Automated Kubernetes deployment, payment idempotency, inventory rollback, distributed Circuit Breaker state, and production-grade security configuration remain future improvements.

The project is designed as an educational microservice demonstration and is not intended as a production-ready e-commerce platform.

## 8. Conclusion

The project demonstrates the main concepts of microservice architecture, including independent services, REST communication, asynchronous messaging, fault tolerance, containerization, Kubernetes orchestration, monitoring, automated testing, load testing, and CI/CD image publishing.