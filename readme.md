# ManEdge_Backend
For a managed edge environment

> **Note:** This project is no longer actively maintained. It is archived to preserve the work completed and may serve as a reference for others exploring similar solutions.

## Overview
ManEdge_Backend was designed as a backend platform to support secure and scalable management of IoT edge devices.

##  Features
- Automated updates and lifecycle handling of device certificates for secure communication.
- User analytics
- Administrative dashboards and insights for system health and device fleet management.
- Conditional + time based device updates
- Secure delivery and version control of firmware packages to edge devices.

## Services
- auth: user and admin auth (pwd based/Google/Apple)
- admin: Users/device management, device registration, 
- device: Device management (CRUD), and
- device-manager: check device messages (heartbeats, energy consumption reports...) and analytics  #Later: separate analytics
- firmware: Firmware binary handling and version control
- assets: for resources
- user: manage user rooms, spaces, devices, devices status
- scenario: device scenarios crud
- scenario-scheduler: scenarios trigger and executor  #Later: separate triggers for scalability   

## Usage (dev)
### Initialising the stack

Make sure you generate a self signed certificate 
and put it under docker/certs/kong along with the key for https
```shell 
cd docker
docker compose up -d
```
Read the file services/unified-openapi.json to check avalabe endpoints

### Device certificates
Iot devices that require a certificate can generate one from
```shell 
curl -k -X 'POST'   'https://localhost:443/admin/devices/device_cert?device_id=123'   -H 'accept: application/json'   -d ''
```
### Device mtls
Devices can register once they show have their certificates, 

## K8s deployment

```shell
kubectl create namespace manedge
kubectl apply -k k8s\base
kubectl port-forward svc/kong 8000:8000 8001:8001
```

Enable environment specific overlay
```shell
kubectl apply -k k8s\overlays\dev
```

Make sure metrics server is running by enabling metrics 
(through a kubectl apply or directly in minikube)
```shell
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
||
minikube addons enable metrics-server
```

To remove the deployment and delete it:
```shell
kubectl delete all --all -n manedge
```
#### Deployment with helm charts

## Considerations and next
- Use  https://github.com/jcrist/msgspec  instead of pydantic
- caching asap


## Status
- **Development:** Discontinued  
- **Purpose:** Archived for reference  