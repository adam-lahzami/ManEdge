# Obverlays redefine configs in specific envirments

## kong

### Base
keep Kong’s core configuration (Deployment, Service, Ingress, maybe a ConfigMap for routes).

### Overlays
- Change the exposed port (dev -> NodePort, prod -> LoadBalancer).
- Change number of replicas (dev -> 1, prod -> MAX).
- Add or remove authentication plugins.
- Different rate-limiting rules.