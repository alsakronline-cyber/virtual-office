#!/bin/bash
set -e

NET="n8n-deployment_default"

echo "--- connecting caddy to $NET ---"
if docker network connect "$NET" n8n-caddy 2>/dev/null; then
  echo "connected"
else
  echo "already connected (or failed)"
fi

echo "--- verifying DNS ---"
docker exec n8n-caddy getent hosts n8n || echo "DNS resolve failed"

echo "--- proxy test ---"
docker exec n8n-caddy wget -q -S -O /dev/null http://n8n:5678/ 2>&1 | head -5 || echo "wget failed"
