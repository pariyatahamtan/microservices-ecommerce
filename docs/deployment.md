# Deployment guide

## Compose
`docker compose up --build -d`; inspect `docker compose ps` and logs via `docker compose logs -f order`. Shut down `docker compose down`; preserve DB volumes unless intentionally deleting.

## Kubernetes demo
The manifests deploy each API and RabbitMQ plus service resources. They use demo container tags; build and push images to a registry, edit image names in deployments, and configure secrets before deploying. Apply with `kubectl apply -f k8s/`. For external access, install an ingress controller and apply the ingress manifest.

## CI
GitHub Actions runs Python compilation and pytest. Deployment automation is intentionally not enabled until a cluster and registry credentials are configured.
