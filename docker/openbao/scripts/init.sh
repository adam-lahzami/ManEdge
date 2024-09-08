#!/bin/sh
mkdir -p ca

if [ -s /ca/rootCA.crt ]; then
    echo "✅ CA File exists and has content"
else
    echo "❌ CA File missing or empty"
fi

# Configurable paths
UNSEAL_KEY_FILE="/opt/openbao/secret/unseal.key" ROOT_TOKEN_FILE="/opt/openbao/secret/root.token"
: >> "$UNSEAL_KEY_FILE"
: >>"$ROOT_TOKEN_FILE"

OPENBAO_ADDR="http://openbao:8200"

# Ensure jq is available
command -v jq >/dev/null 2>&1 || { echo >&2 "jq is required but not installed."; exit 1; }

echo "⏳ Waiting for OpenBao to respond..."
MAX_RETRIES=30
COUNT=0

while true; do
  response=$(curl -s http://openbao:8200/v1/sys/health)
  status=$?

  if [ "$status" -eq 0 ]; then
    echo "✅ OpenBao responded:"
    echo "$response"
    break
  fi

  COUNT=$((COUNT + 1))
  echo "⏳ Retry $COUNT/$MAX_RETRIES..."

  if [ "$COUNT" -ge "$MAX_RETRIES" ]; then
    echo "❌ OpenBao did not respond in time."
    exit 1
  fi

  sleep 2
done



# Check if OpenBao is initialized
is_initialized=$(curl -s "$OPENBAO_ADDR/v1/sys/init" | jq -r .initialized)

if [[ "$is_initialized" == "true" ]]; then
    echo "✅ OpenBao is initialized."

    if [[ ! -s "$ROOT_TOKEN_FILE" ]]; then
        echo "❌ Error: $ROOT_TOKEN_FILE is empty or unreadable. Cannot proceed."
        exit 1
    fi

    ROOT_TOKEN=$(cat "$ROOT_TOKEN_FILE")

    # Check if it's sealed
    is_sealed=$(curl -s "$OPENBAO_ADDR/v1/sys/seal-status" | jq -r .sealed)

    if [[ "$is_sealed" == "true" ]]; then
        echo "🔐 OpenBao is sealed. Attempting to unseal..."

        # If unseal key file doesn't exist, fail gracefully
        if [[ ! -f "$UNSEAL_KEY_FILE" ]]; then
            echo "⚠️ Unseal key file not found. Cannot unseal without it."
            exit 1
        fi

        UNSEAL_KEY=$(cat "$UNSEAL_KEY_FILE")

        curl -s --request POST \
            --data "{\"key\": \"$UNSEAL_KEY\"}" \
            "$OPENBAO_ADDR/v1/sys/unseal" | jq

        echo "✅ Unseal attempt complete."
    else
        echo "🔓 OpenBao is already unsealed."
        UNSEAL_KEY=$(cat "$UNSEAL_KEY_FILE")
    fi

else
    echo "🧪 OpenBao is not initialized. Initializing now..."

    # Generate unseal key and root token
    INIT_RESPONSE=$(curl -s --request PUT \
        --data '{"secret_shares": 1, "secret_threshold": 1}' \
        "$OPENBAO_ADDR/v1/sys/init")

    if [[ -z "$INIT_RESPONSE" ]]; then
        echo "❌ Error: Empty response from init. OpenBao may already be initialized or unreachable."
        curl -s "$OPENBAO_ADDR/v1/sys/init" | jq
        exit 1
    fi

    if echo "$INIT_RESPONSE" | jq -e '.errors' > /dev/null; then
        echo "❌ Error: Init failed. Response: $INIT_RESPONSE"
        exit 1
    fi

    UNSEAL_KEY=$(echo "$INIT_RESPONSE" | jq -r '.keys_base64[0]')
    ROOT_TOKEN=$(echo "$INIT_RESPONSE" | jq -r '.root_token')

    # Validate extracted values
    if [[ -z "$UNSEAL_KEY" ]] || [[ -z "$ROOT_TOKEN" ]] || [[ "$ROOT_TOKEN" == "null" ]]; then
        echo "❌ Error: Failed to extract valid unseal key or root token. Response: $INIT_RESPONSE"
        exit 1
    fi

    # Save unseal key to file
    echo "$UNSEAL_KEY" > "$UNSEAL_KEY_FILE"
    chmod 600 "$UNSEAL_KEY_FILE"

    echo "$ROOT_TOKEN" > "$ROOT_TOKEN_FILE"
    chmod 600 "$ROOT_TOKEN_FILE"

    echo "✅ OpenBao initialized."
    echo "🔐 Unseal key saved to $UNSEAL_KEY_FILE"
    echo "🔑 Root token: $ROOT_TOKEN"

    # Unseal immediately
    curl -s --request POST \
        --data "{\"key\": \"$UNSEAL_KEY\"}" \
        "$OPENBAO_ADDR/v1/sys/unseal" | jq

    echo "✅ OpenBao unsealed."
fi

echo "⏳ Waiting for OpenBao to be ready (initialised+unsealed)..."
MAX_RETRIES=30
COUNT=0
until curl -s http://openbao:8200/v1/sys/health | jq -e '.initialized == true and .sealed == false' > /dev/null; do
  sleep 2
  response=$(curl -s http://openbao:8200/v1/sys/health)
  echo "$response"
  COUNT=$((COUNT+1))
  echo "⏳ Retry..."
  if [ "$COUNT" -ge "$MAX_RETRIES" ]; then
    echo "❌ OpenBao did not initialize in time."
    exit 1
  fi
done

if [[ "$is_initialized" == "true" ]]; then
  echo "Already initialised, won't regenerate"
else
  echo "🔐 Mounting PKI engine..."
  curl --silent --header "X-Vault-Token: $ROOT_TOKEN" \
       --request POST \
       --data '{"type":"pki"}' \
       http://openbao:8200/v1/sys/mounts/pki

  echo "📄 override  root certificate max ttl..."
  curl --silent --header "X-Vault-Token: $ROOT_TOKEN" \
     --request POST \
     --data '{"max_lease_ttl": "876000h"}' \
     http://openbao:8200/v1/sys/mounts/pki/tune

  echo "📄 Generating root certificate..."
  RESPONSE=$(curl --silent --header "X-Vault-Token: $ROOT_TOKEN" \
       --request POST \
       --data '{"common_name":"manedge.app","ttl":"87600h"}' \
       http://openbao:8200/v1/pki/root/generate/internal)

  echo "$RESPONSE"
  echo "$RESPONSE" | jq -r '.data.certificate' > /ca/rootCA.crt
  echo "📄 Display root certificate..."
  cat /ca/rootCA.crt
  #cat /ca/openbao-root-ca.pem

  echo "🔗 Configuring issuing URLs..."
  curl --silent --header "X-Vault-Token: $ROOT_TOKEN" \
       --request POST \
       --data '{"issuing_certificates":"http://openbao:8200/v1/pki/ca","crl_distribution_points":"http://openbao:8200/v1/pki/crl"}' \
       http://openbao:8200/v1/pki/config/urls
  #todo change the urls, issuing_certificates, crl_distribution_points
  echo "📦 Creating device role..."
  curl --silent --header "X-Vault-Token: $ROOT_TOKEN" \
       --request POST \
       --data '{
         "allowed_domains": "manedge.app",
         "allow_subdomains": true,
         "allow_any_name": true,
         "max_ttl": "8760h"
       }' \
       http://openbao:8200/v1/pki/roles/iot-device

  echo "✅ OpenBao PKI setup complete."
fi
