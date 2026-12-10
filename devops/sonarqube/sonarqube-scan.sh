#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
: "${SONAR_TOKEN:?Export SONAR_TOKEN before running the scanner.}"

compose_file=devops/sonarqube/docker-compose.sonar.yml
docker compose -f "$compose_file" up -d sonarqube

for ((attempt = 1; attempt <= 60; attempt++)); do
    if curl -fsS http://localhost:9000/api/system/status 2>/dev/null | grep -q '"status":"UP"'; then
        docker compose -f "$compose_file" run --rm sonar-scanner
        exit 0
    fi
    sleep 5
done

echo "SonarQube did not become ready. Check the sonarqube service logs." >&2
exit 1
