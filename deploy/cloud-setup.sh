#!/bin/bash
# Cloud VM Setup Script for AI Employee (Oracle Cloud Free Tier)
# Run this on a fresh Ubuntu 22.04+ VM
# Usage: ssh user@VM_IP 'bash -s' < deploy/cloud-setup.sh

set -euo pipefail

echo "=== AI Employee Cloud Setup ==="

# --- System packages ---
echo "[1/7] Installing system packages..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3 python3-pip python3-venv \
    nodejs npm \
    git curl wget \
    docker.io docker-compose-plugin \
    nginx certbot python3-certbot-nginx

# Add current user to docker group
sudo usermod -aG docker $USER

# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# Install PM2
sudo npm install -g pm2

# Install Claude Code
sudo npm install -g @anthropic-ai/claude-code

echo "[2/7] Creating project directory..."
mkdir -p ~/ai-employee
cd ~/ai-employee

# --- Clone or copy project ---
echo "[3/7] Setting up project..."
if [ -d ".git" ]; then
    git pull origin main
else
    echo "NOTE: Clone your repo here or scp the project files"
    echo "  git clone YOUR_REPO_URL ."
    echo "  OR: scp -r -i ~/.ssh/ai-employee-oci user@local:X:/ai-employee/* ."
fi

# --- Python dependencies ---
echo "[4/7] Installing Python dependencies..."
cd ~/ai-employee/watchers
uv venv
uv sync
cd ~/ai-employee

# --- Node dependencies ---
echo "[5/7] Installing Node dependencies..."
cd ~/ai-employee/mcp_servers/email-mcp && npm install
cd ~/ai-employee/mcp_servers/odoo-mcp && npm install
cd ~/ai-employee

# --- Vault directory structure ---
echo "[6/7] Ensuring vault structure..."
for dir in Inbox Needs_Action Plans In_Progress Pending_Approval Approved Rejected Done Logs Briefings Accounting Invoices; do
    mkdir -p ~/ai-employee/vault/$dir
done

# --- Systemd services ---
echo "[7/7] Installing systemd services..."
sudo cp ~/ai-employee/deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload

# Enable services (don't start yet — need .env first)
for svc in ai-employee-orchestrator ai-employee-gmail-watcher ai-employee-file-watcher ai-employee-finance-watcher; do
    sudo systemctl enable $svc
done

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Copy .env file:  scp .env user@VM_IP:~/ai-employee/.env"
echo "  2. Copy credentials: scp credentials.json user@VM_IP:~/ai-employee/watchers/"
echo "  3. Copy token.json:  scp token.json user@VM_IP:~/ai-employee/watchers/"
echo "  4. Start Odoo:       cd ~/ai-employee && docker compose up -d"
echo "  5. Start services:   sudo systemctl start ai-employee-orchestrator"
echo "  6. Check status:     sudo systemctl status ai-employee-*"
echo "  7. Set up vault sync: see deploy/vault-sync.sh"
