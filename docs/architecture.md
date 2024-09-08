# ManEdge Backend Architecture

## Overview

The ManEdge backend is a modular microservices-based system designed to manage IoT devices, firmware updates, and user authentication. It is built with FastAPI, deployed on Kubernetes, and secured via OAuth2 and proxy layers.

## Services

### 1. Admin Service
- Handles admin authentication via email/password.
- Allows device registration and firmware version updates.

### 2. Device Service
- Manages device metadata (serial number, MAC address, device type).
- Provides device lookup and firmware eligibility.

### 3. Firmware Service
- Stores and serves firmware binaries.
- Determines if a device needs an update.

### 4. Auth Service
- Manages end-user authentication via Google and Apple.
- Handles OAuth2 flows and token issuance.

### 5. Gateway Service
- Acts as an API gateway.
- Routes requests to appropriate services.
- Handles rate limiting, logging, and proxying.

## Communication Flow

- Services communicate via REST APIs.
- Gateway routes external traffic to internal services.
- Kubernetes Ingress Controller handles external access and TLS termination.

## Deployment notes

- All services are containerized and deployed via Kubernetes.
- Load balancing is handled by Kubernetes Services and Ingress.
- Secrets are managed via Kubernetes Secrets.
