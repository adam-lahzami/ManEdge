#!/bin/bash
DEVICE_ID="device-001"
CN="${DEVICE_ID}.manedge.app"
TTL="24h"

echo "Requesting cert using CN ${CN} and ttl ${TTL}"
DATA=$(printf '{"common_name": "%s", "ttl": "%s"}' "$CN" "$TTL")

#curl --silent --header "X-Vault-Token: root" --request POST --data "$DATA" http://localhost:8200/v1/pki/issue/iot-device

RESPONSE=$(curl --silent --header "X-Vault-Token: root" --request POST --data "$DATA" http://openbao:8200/v1/pki/issue/iot-device)

mkdir -p certs/${DEVICE_ID}
echo "$RESPONSE" | jq -r '.data.certificate' > certs/${DEVICE_ID}/cert.pem
echo "$RESPONSE" | jq -r '.data.private_key' > certs/${DEVICE_ID}/key.pem
echo "$RESPONSE" | jq -r '.data.issuing_ca' > certs/${DEVICE_ID}/ca.pem