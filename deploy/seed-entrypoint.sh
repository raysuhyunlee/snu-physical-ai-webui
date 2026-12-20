#!/usr/bin/env bash
set -euo pipefail

# Seeds the bundled initial data (database, uploads, vector DB) into the data
# directory on first start, when no database exists yet.
#
# SEED_DATA_ON_START:
#   auto  (default) - seed only when $DATA_DIR/webui.db does not exist
#   force           - always overwrite files from the seed directory
#   false           - disable seeding
SEED_DIR="${SEED_DATA_DIR:-/app/backend/data-seed}"
DATA_DIR="${DATA_DIR:-/app/backend/data}"
SEED_MODE="${SEED_DATA_ON_START:-auto}"

if [[ "$SEED_MODE" != "false" && -f "$SEED_DIR/webui.db" ]]; then
  if [[ "$SEED_MODE" == "force" || ! -f "$DATA_DIR/webui.db" ]]; then
    echo "[seed] Copying initial data from $SEED_DIR to $DATA_DIR (mode=$SEED_MODE)"
    mkdir -p "$DATA_DIR"
    cp -a "$SEED_DIR/." "$DATA_DIR/"
    echo "[seed] Initial data ready."
  else
    echo "[seed] Existing database found in $DATA_DIR; skipping seed."
  fi
fi

exec "$@"
