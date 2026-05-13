#!/usr/bin/env bash
set -e

HOST="$1"
PORT="$2"
shift 2

if [ -z "$HOST" ] || [ -z "$PORT" ]; then
  echo "Usage: $0 host port -- command args..."
  exit 1
fi

echo "Waiting for ${HOST}:${PORT}..."
# loop until TCP connection succeeds
while ! bash -c "</dev/tcp/${HOST}/${PORT}" >/dev/null 2>&1; do
  echo "Waiting for ${HOST}:${PORT}..."
  sleep 1
done

echo "${HOST}:${PORT} is available - executing command"
exec "$@"
