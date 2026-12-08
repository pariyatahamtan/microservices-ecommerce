# Deployment Guide

## 1. Docker Compose

Start the complete application:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

View service logs:

```bash
docker compose logs -f order
```

Stop the application:

```bash
docker compose down
```

## 2. Kubernetes Deployment

The `k8s/` directory contains Kubernetes manifests for the five microservices, their databases, RabbitMQ, API Gateway, Prometheus, Grafana, and cAdvisor.

The project was tested locally using Minikube.

Check cluster resources:

```bash
kubectl get nodes
kubectl get pods -n ecommerce
kubectl get services -n ecommerce
```

The Nginx Ingress Controller provides external access through the `ecommerce.local` host.

For local testing, port-forward the Ingress Controller:

```bash
kubectl port-forward --address 127.0.0.1 -n ingress-nginx service/ingress-nginx-controller 8082:80
```

Keep this command running while testing the application.

## 3. Monitoring

Prometheus collects service metrics and cAdvisor container metrics.

Grafana provides dashboards for:

- HTTP request rate
- Average response time
- Container CPU usage
- Container memory usage
- Total HTTP requests
- Service health
- HTTP error percentage

A service-down alert rule is configured in Grafana.

## 4. CI/CD

GitHub Actions runs automatically on pushes to the `main` branch and pull requests.

The workflow:

1. Checks out the repository.
2. Sets up Python.
3. Installs test dependencies.
4. Compiles Python files.
5. Runs pytest.
6. Builds Docker images for all five services.
7. Publishes the images to GitHub Container Registry (GHCR).

Kubernetes deployment is currently performed manually. Automated deployment requires a configured remote or self-hosted Kubernetes runner and appropriate cluster credentials.

## 5. Load Testing

The k6 test script is located at:

`load-tests/load-test.js`

Run the test using Docker:

```bash
docker run --rm -i grafana/k6 run - < load-tests/load-test.js
```

The test targets the User Service health endpoint through the local Ingress.

Results are stored in:

`load-tests/results/load-test-summary.json`