Backend Specifications
- auth service
    - register/log admins (only admins can log admins)
    - register/log users (via oauth)
  
- Admin
    - Authentication
        - Login (via email and password only)
    - Register device
        -  POST (serial_number, mac_address and device_type) to be saved in the database (serial_number, mac_address and device_type) thus generating a device_id (bson)
        -  POST returns device object out of a mac address if device has been added
        -  GET returns the latest firmware binary via the supplied device_id, if the device already has the latest firmware, do not return a binary.
        -  PUT edits the device's object with the latest firmware version

- End-User
    - Authentication
        - Login (can login using google or apple)
        - Signup (can signup with google/apple)

- Models
  - Device
```json
  {
    "device_id": "manedge:iot:device:unique-id",
    "serial_number": "manedge-2025-12345",
    "mac_address": "FF:FF:EE:EE:FF:FF",
    "device_type": "TEKEOS_PRISE",
    "local_ip": "192.168.1.22",
    "owner_id": "dae7dhza-ze65ed-cz9dezf",
    "latest_firmware": {
      "url": "https://manedge.tn/v1.2.3.bin",
      "signature": "3045022100...",
      "is_breaking":false,
      "version": "2.0.0"
    },
    "current_firmware": {
      "url": "https://manedge.tn/v1.2.3.bin",
      "signature": "3045022100...",
      "is_breaking":true,
      "version": "1.0.0"
    },
    "credentials": {
      "mqtt": {
        "broker": "mqtts://iot1.manedge:8883"
      },
      "api_key": "ak_1234567890abcdef"
    },
    "configuration": {
      "polling_interval": 300,
      "heartbeat_timeout": 3600
    },
    "certificates": {
      "ca_cert": "-----BEGIN CERTIFICATE-----...",
      "client_cert": "-----BEGIN CERTIFICATE-----..."
    }
  }
```


## Non-Functional Requirements

| Category         | Description                                                               |
|------------------|----------------------------------------------------------------------------|
| Scalability      | Horizontal scaling via Kubernetes HPA and KEDA                            |
| Availability     | Redundant pods, health checks, and rolling updates                        |
| Security         | OAuth2, HTTPS, secret management                                      |
| Performance      | Load testing with Locust, caching strategies                              |
| Observability    | Centralized logging, metrics via Prometheus/Grafana, distributed tracing  |
