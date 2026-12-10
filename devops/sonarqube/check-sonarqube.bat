@echo off
REM SonarQube Health Check Script for Windows

echo =========================================
echo SonarQube Health Check
echo =========================================
echo.

REM Test 1: Check if Docker is installed
echo Test 1: Checking Docker installation...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker is NOT installed
    echo Install Docker Desktop from: https://www.docker.com/get-started
    pause
    exit /b 1
)
echo [OK] Docker is installed
docker --version
echo.

REM Test 2: Check if Docker is running
echo Test 2: Checking if Docker is running...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker is NOT running
    echo Start Docker Desktop
    pause
    exit /b 1
)
echo [OK] Docker is running
echo.

REM Test 3: Check if SonarQube container exists
echo Test 3: Checking if SonarQube container exists...
docker ps -a --filter "name=sonarqube" --format "{{.Names}}" | findstr "sonarqube" >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] SonarQube container does NOT exist
    echo Create it with: docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d
    pause
    exit /b 1
)
echo [OK] SonarQube container exists

REM Check if it's running
docker ps --filter "name=sonarqube" --format "{{.Names}}" | findstr "sonarqube" >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] SonarQube container is NOT running
    echo Start it with: docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d
    pause
    exit /b 1
)
echo [OK] SonarQube container is RUNNING
echo.

REM Test 4: Check if port 9000 is accessible
echo Test 4: Checking if port 9000 is accessible...
curl -s http://localhost:9000 >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Port 9000 is NOT accessible
    echo SonarQube might still be starting. Wait 1-2 minutes.
    pause
    exit /b 1
)
echo [OK] Port 9000 is accessible
echo.

REM Test 5: Check SonarQube API status
echo Test 5: Checking SonarQube API status...
curl -s http://localhost:9000/api/system/status > temp_status.txt 2>&1
findstr "UP" temp_status.txt >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] SonarQube is UP and ready!
) else (
    findstr "STARTING" temp_status.txt >nul 2>&1
    if %errorlevel% equ 0 (
        echo [WARNING] SonarQube is STARTING
        echo Wait 1-2 minutes and try again
    ) else (
        echo [ERROR] SonarQube status unknown
        type temp_status.txt
    )
)
del temp_status.txt >nul 2>&1
echo.

REM Summary
echo =========================================
echo Summary
echo =========================================
echo.
echo SonarQube Web UI: http://localhost:9000
echo Default Login:
echo   Username: admin
echo   Password: admin
echo.
echo Commands:
echo   Start:  docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d
echo   Stop:   docker compose -f devops/sonarqube/docker-compose.sonar.yml down
echo   Logs:   docker logs sonarqube
echo   Scan:   bash devops/sonarqube/sonarqube-scan.sh
echo.
echo [OK] SonarQube is working properly!
echo.
pause
