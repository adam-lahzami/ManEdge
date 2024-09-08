#!/bin/sh

echo "Initialising volumes"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
echo "Running $SCRIPT_DIR"

"$SCRIPT_DIR/openbao.sh"
"$SCRIPT_DIR/kong.sh"
"$SCRIPT_DIR/mosquito.sh"

exit 0