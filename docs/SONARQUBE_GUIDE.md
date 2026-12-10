# SonarQube

Run these commands from the repository root. Start the local SonarQube service with Docker Compose.

```sh
docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d sonarqube
```

Open <http://localhost:9000>, create a project with key `college-erp`, and generate an analysis token. Export it as `SONAR_TOKEN` in your shell (in PowerShell, set `$env:SONAR_TOKEN`). Start the scan once SonarQube is ready.

```sh
docker compose -f devops/sonarqube/docker-compose.sonar.yml run --rm sonar-scanner
```

On a machine with Bash, the [scan helper](../devops/sonarqube/sonarqube-scan.sh) starts the service and waits for it before running the scan. Use [the Bash health check](../devops/sonarqube/check-sonarqube.sh) or [the Windows health check](../devops/sonarqube/check-sonarqube.bat) to diagnose startup issues.

The [scanner configuration](../devops/sonarqube/sonar-project.properties) points to the FastAPI and Next.js sources and the backend test suite. Review the results in the SonarQube dashboard.

```sh
docker compose -f devops/sonarqube/docker-compose.sonar.yml logs -f sonarqube
docker compose -f devops/sonarqube/docker-compose.sonar.yml down
```
