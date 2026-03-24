#!/bin/bash
# ════════════════════════════════════════════════════════════════
#  NexusAI — One-command setup & launch script
#  Usage: chmod +x scripts/setup.sh && ./scripts/setup.sh
# ════════════════════════════════════════════════════════════════

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}"
echo "  ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗ █████╗ ██╗"
echo "  ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝██╔══██╗██║"
echo "  ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗███████║██║"
echo "  ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║██╔══██║██║"
echo "  ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║██║  ██║██║"
echo "  ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝╚═╝"
echo -e "${NC}"
echo -e "${BLUE}  AI Trading System v4.0 — PhD Quant | Master PM | Wall Street${NC}"
echo ""

# 1. Check Docker
echo -e "${YELLOW}[1/5] Checking Docker...${NC}"
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Docker not found. Install from: https://docker.com/products/docker-desktop${NC}"
    exit 1
fi
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${RED}Docker Compose not found.${NC}"
    exit 1
fi
echo -e "${GREEN}  ✓ Docker is installed${NC}"

# 2. Create .env if missing
echo -e "${YELLOW}[2/5] Setting up environment...${NC}"
if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${YELLOW}  ⚠  .env created from template — add your Alpaca API keys!${NC}"
    echo -e "${YELLOW}     Edit .env before continuing (or press Enter to use demo mode)${NC}"
    read -p "     Press Enter to continue with demo mode..." dummy
else
    echo -e "${GREEN}  ✓ .env already exists${NC}"
fi

# 3. Create model directory
echo -e "${YELLOW}[3/5] Creating directories...${NC}"
mkdir -p backend/models/weights logs
touch backend/models/__init__.py
touch backend/routers/__init__.py
touch backend/services/__init__.py
echo -e "${GREEN}  ✓ Directories ready${NC}"

# 4. Build & start Docker stack
echo -e "${YELLOW}[4/5] Building Docker images (first run takes 3-5 min)...${NC}"
docker-compose down --remove-orphans 2>/dev/null || true
docker-compose build --no-cache

echo -e "${YELLOW}[5/5] Starting all services...${NC}"
docker-compose up -d

# 5. Health check
echo ""
echo -e "${YELLOW}Waiting for services to be healthy...${NC}"
sleep 8

MAX=30
COUNT=0
until curl -s http://localhost:8000/health > /dev/null 2>&1 || [ $COUNT -ge $MAX ]; do
    printf "."
    sleep 2
    COUNT=$((COUNT+1))
done
echo ""

if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}"
    echo "  ╔══════════════════════════════════════════════════════╗"
    echo "  ║         🚀  NexusAI is LIVE!                        ║"
    echo "  ╠══════════════════════════════════════════════════════╣"
    echo "  ║  Dashboard  →  http://localhost:80                   ║"
    echo "  ║  API Docs   →  http://localhost:8000/docs            ║"
    echo "  ║  Backend    →  http://localhost:8000                 ║"
    echo "  ║  Database   →  localhost:5432                        ║"
    echo "  ║  Redis      →  localhost:6379                        ║"
    echo "  ╠══════════════════════════════════════════════════════╣"
    echo "  ║  Stop:   docker-compose down                         ║"
    echo "  ║  Logs:   docker-compose logs -f backend              ║"
    echo "  ║  Restart: docker-compose restart backend             ║"
    echo "  ╚══════════════════════════════════════════════════════╝"
    echo -e "${NC}"
else
    echo -e "${YELLOW}Services starting slowly — check logs:${NC}"
    echo "  docker-compose logs -f"
    echo ""
    echo "  Dashboard will be at: http://localhost:80"
fi
