# Platinum Tier: Cloud Deployment Guide

## Architecture

```
┌──────────────────────────────────┐    ┌──────────────────────────────────┐
│          CLOUD VM (24/7)         │    │          LOCAL (Your PC)         │
│                                  │    │                                  │
│  Gmail Watcher ──┐               │    │  WhatsApp Watcher               │
│  File Watcher  ──┤→ Orchestrator │    │  Orchestrator (Local)           │
│  Finance Watcher─┘  (draft-only) │    │  (approvals + execution)        │
│                                  │    │                                  │
│  Odoo (Docker) ← Odoo MCP       │    │  Human-in-the-loop              │
│  Email MCP (draft only)          │    │  Email MCP (send)               │
│                                  │    │  Payment execution              │
│  Vault ──── Git sync ──────────────────── Vault                        │
└──────────────────────────────────┘    └──────────────────────────────────┘
```

## Step 1: Get an OCI Account

1. Go to https://www.oracle.com/cloud/free/
2. Sign up (credit card required but won't be charged)
3. Wait for account activation (can take up to 24 hours)

## Step 2: Configure OCI CLI

```bash
# Install OCI CLI
# Windows (PowerShell):
powershell -Command "Invoke-WebRequest https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.ps1 -OutFile install.ps1; ./install.ps1"

# Configure
oci setup config
# Follow prompts — you'll need your tenancy OCID, user OCID, and region
# These are in OCI Console > Profile > Tenancy/User
```

## Step 3: Set Up Networking (One-time)

In the OCI Console:
1. Go to **Networking > Virtual Cloud Networks**
2. Click **Start VCN Wizard** > **Create VCN with Internet Connectivity**
3. Name it `ai-employee-vcn`, accept defaults, create
4. Note the **public subnet OCID** (you'll need it)
5. Go to the subnet's **Security Lists** > **Default**
6. Add ingress rules for:
   - Port 8069 (Odoo) — source 0.0.0.0/0
   - Port 443 (HTTPS) — source 0.0.0.0/0
   - Port 80 (HTTP) — source 0.0.0.0/0

## Step 4: Get Image OCID

In OCI Console:
1. Go to **Compute > Custom Images** or **Platform Images**
2. Find **Canonical Ubuntu 22.04 Minimal aarch64**
3. Copy the image OCID

## Step 5: Create the Instance

Edit `deploy/oci-create-instance.sh` with your OCIDs, then:

```bash
# From your local machine (Git Bash on Windows):
chmod +x deploy/oci-create-instance.sh
./deploy/oci-create-instance.sh

# This retries every 60s until an Ampere A1 is available
# Leave it running — it'll notify you when it succeeds
```

### Alternative: Use the OCI Console
If the CLI keeps failing, try manually in the console:
1. **Compute > Instances > Create Instance**
2. Shape: **VM.Standard.A1.Flex** (2 OCPU, 12GB RAM)
3. Image: Ubuntu 22.04 Minimal (aarch64)
4. Upload your SSH public key (`~/.ssh/ai-employee-oci.pub`)
5. Keep trying — refresh page every few minutes

### Pro tips for getting an A1 instance:
- Try different **availability domains** (AD-1, AD-2, AD-3)
- Try different **regions** (US-Ashburn, US-Phoenix, etc.)
- Early morning (4-6 AM UTC) often has better availability
- The retry script automates this — just let it run

## Step 6: Deploy to the VM

Once you have the VM IP:

```bash
VM_IP="YOUR_VM_IP"

# Run setup script remotely
ssh -i ~/.ssh/ai-employee-oci ubuntu@$VM_IP 'bash -s' < deploy/cloud-setup.sh

# Copy secrets (NEVER commit these)
scp -i ~/.ssh/ai-employee-oci .env ubuntu@$VM_IP:~/ai-employee/.env
scp -i ~/.ssh/ai-employee-oci watchers/credentials.json ubuntu@$VM_IP:~/ai-employee/watchers/
scp -i ~/.ssh/ai-employee-oci watchers/token.json ubuntu@$VM_IP:~/ai-employee/watchers/

# SSH in and start services
ssh -i ~/.ssh/ai-employee-oci ubuntu@$VM_IP
cd ~/ai-employee
docker compose up -d        # Start Odoo
sudo systemctl start ai-employee-orchestrator
sudo systemctl start ai-employee-gmail-watcher
sudo systemctl start ai-employee-file-watcher
```

## Step 7: Set Up Vault Sync

```bash
# On Cloud VM:
cd ~/ai-employee
git remote add origin YOUR_REPO_URL
AGENT_ZONE=cloud ./deploy/vault-sync.sh &

# On Local (Git Bash):
cd /x/ai-employee
AGENT_ZONE=local ./deploy/vault-sync.sh &
```

## Step 8: Verify Platinum Demo

The minimum passing gate:
1. **Send an email** to your Gmail while your PC is offline
2. **Cloud detects it** → creates action file → drafts reply → writes approval file
3. **Turn on your PC** → vault syncs → you see the approval in Obsidian
4. **Move file to Approved/** → vault syncs → Cloud (or Local) executes send
5. **Check Done/** → task completed, logged

## Monitoring

```bash
# Check all services
sudo systemctl status ai-employee-*

# View logs
sudo journalctl -u ai-employee-orchestrator -f
sudo journalctl -u ai-employee-gmail-watcher -f

# Check Odoo
docker compose logs odoo

# Check vault sync
git log --oneline -10
```
