
# Resolve current script directory
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)

# Run the port check
"$SCRIPT_DIR/check_port_443.sh"
PORT_STATUS=$?

if [ "$PORT_STATUS" -eq 1 ]; then
    echo "Aborting startup: Port 443 is already in use."
#    exit 1
elif [ "$PORT_STATUS" -eq 2 ]; then
    echo "Warning: Could not verify port status. Proceeding with caution."
else
    echo "Port 443 is available. Continuing startup..."
fi

echo "Checkout to the staging branch"
git checkout -b staging origin/staging

echo "Checkout to the root directory"
GIT_ROOT=$(git rev-parse --show-toplevel)
cd "$GIT_ROOT" || exit 9

DOMAIN="manedge.app"
LE_DIR="/etc/letsencrypt/live/$DOMAIN"       # Let's Encrypt live cert path
TARGET_DIR="./docker/certs/kong"

if [ ! -d "$LE_DIR" ]; then
    echo "❌ Certificate directory not found: $LE_DIR"
    exit 1
fi

mkdir -p "$TARGET_DIR"

cp "$LE_DIR/fullchain.pem" "$TARGET_DIR/cert.pem"
cp "$LE_DIR/privkey.pem"   "$TARGET_DIR/key.pem"

echo "✅ Certificates copied to $TARGET_DIR"

echo "✅ Rebuild docker imagesq"
chown 1001:1001 -R ./
chmod 777 -R ./
docker compose -f ./docker/docker-compose.yml build --no-cache
echo "✅ Image build finished"

echo "Updating access rights"
chown 1001:1001 -R ./
chmod 700 -R ./

cd docker  || exit 9
echo "Stoping running stack..."
docker compose down

echo "Starting docker stack..."
docker compose up -d

exit 0