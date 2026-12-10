#!/bin/bash

# SonarQube Health Check Script
# This script checks if SonarQube is working properly

echo "========================================="
echo "🔍 SonarQube Health Check"
echo "========================================="
echo ""

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test 1: Check if Docker is installed
echo "Test 1: Checking Docker installation..."
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✓ Docker is installed${NC}"
    docker --version
else
    echo -e "${RED}✗ Docker is NOT installed${NC}"
    echo "  Install Docker from: https://www.docker.com/get-started"
    exit 1
fi
echo ""

# Test 2: Check if Docker is running
echo "Test 2: Checking if Docker is running..."
if docker info &> /dev/null; then
    echo -e "${GREEN}✓ Docker is running${NC}"
else
    echo -e "${RED}✗ Docker is NOT running${NC}"
    echo "  Start Docker Desktop or Docker service"
    exit 1
fi
echo ""

# Test 3: Check if SonarQube container exists
echo "Test 3: Checking if SonarQube container exists..."
if docker ps -a --filter "name=sonarqube" --format "{{.Names}}" | grep -q "sonarqube"; then
    echo -e "${GREEN}✓ SonarQube container exists${NC}"
    
    # Check if it's running
    if docker ps --filter "name=sonarqube" --format "{{.Names}}" | grep -q "sonarqube"; then
        echo -e "${GREEN}✓ SonarQube container is RUNNING${NC}"
        docker ps --filter "name=sonarqube" --format "  Status: {{.Status}}"
    else
        echo -e "${YELLOW}⚠ SonarQube container exists but is NOT running${NC}"
        echo "  Start it with: docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d"
        exit 1
    fi
else
    echo -e "${RED}✗ SonarQube container does NOT exist${NC}"
    echo "  Create it with: docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d"
    exit 1
fi
echo ""

# Test 4: Check if port 9000 is accessible
echo "Test 4: Checking if SonarQube port 9000 is accessible..."
if curl -s http://localhost:9000 > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Port 9000 is accessible${NC}"
else
    echo -e "${RED}✗ Port 9000 is NOT accessible${NC}"
    echo "  SonarQube might still be starting. Wait 1-2 minutes."
    exit 1
fi
echo ""

# Test 5: Check SonarQube API status
echo "Test 5: Checking SonarQube API status..."
STATUS=$(curl -s http://localhost:9000/api/system/status 2>/dev/null)

if echo "$STATUS" | grep -q '"status":"UP"'; then
    echo -e "${GREEN}✓ SonarQube is UP and ready!${NC}"
    echo "  $STATUS"
elif echo "$STATUS" | grep -q '"status":"STARTING"'; then
    echo -e "${YELLOW}⚠ SonarQube is STARTING${NC}"
    echo "  Wait 1-2 minutes and try again"
    echo "  $STATUS"
elif echo "$STATUS" | grep -q '"status":"DOWN"'; then
    echo -e "${RED}✗ SonarQube is DOWN${NC}"
    echo "  Check logs: docker logs sonarqube"
    exit 1
else
    echo -e "${RED}✗ Cannot get SonarQube status${NC}"
    echo "  Response: $STATUS"
    exit 1
fi
echo ""

# Test 6: Check if project exists
echo "Test 6: Checking if project 'college-erp' exists..."
PROJECT_CHECK=$(curl -s -u admin:admin "http://localhost:9000/api/projects/search?projects=college-erp" 2>/dev/null)

if echo "$PROJECT_CHECK" | grep -q '"key":"college-erp"'; then
    echo -e "${GREEN}✓ Project 'college-erp' exists${NC}"
    echo "  View at: http://localhost:9000/dashboard?id=college-erp"
else
    echo -e "${YELLOW}⚠ Project 'college-erp' does NOT exist yet${NC}"
    echo "  Run a scan to create it: bash devops/sonarqube/sonarqube-scan.sh"
fi
echo ""

# Test 7: Check container logs for errors
echo "Test 7: Checking recent logs for errors..."
ERROR_COUNT=$(docker logs sonarqube --tail 50 2>&1 | grep -i "error" | wc -l)

if [ "$ERROR_COUNT" -eq 0 ]; then
    echo -e "${GREEN}✓ No errors in recent logs${NC}"
else
    echo -e "${YELLOW}⚠ Found $ERROR_COUNT error(s) in recent logs${NC}"
    echo "  View full logs: docker logs sonarqube"
fi
echo ""

# Summary
echo "========================================="
echo "📊 Summary"
echo "========================================="
echo ""
echo "SonarQube Web UI: http://localhost:9000"
echo "Default Login:"
echo "  Username: admin"
echo "  Password: admin"
echo ""
echo "Commands:"
echo "  Start:  docker compose -f devops/sonarqube/docker-compose.sonar.yml up -d"
echo "  Stop:   docker compose -f devops/sonarqube/docker-compose.sonar.yml down"
echo "  Logs:   docker logs sonarqube"
echo "  Scan:   bash devops/sonarqube/sonarqube-scan.sh"
echo ""
echo -e "${GREEN}✓ SonarQube is working properly!${NC}"
echo ""
