#!/bin/bash
# OCI Free Tier Instance Creation — with retry for Ampere A1 availability
#
# Pre-configured for Anas's account (UAE East / Dubai)
# The Ampere A1 instances are often out of capacity — this script retries
# every 60 seconds until one is provisioned.
#
# Free tier limits: 4 OCPU, 24GB RAM total
# This script requests: 2 OCPU, 12GB RAM
#
# Usage (from Git Bash):
#   bash deploy/oci-create-instance.sh
#
# Leave it running — it will notify you when it succeeds.

set -euo pipefail

# === Account config (Dubai) ===
OCI="C:/Users/anask/bin/oci.exe"
COMPARTMENT_ID="ocid1.tenancy.oc1..aaaaaaaaybay5j5e4g4u6nqwnukqfjsow2p4d7jorkrxndvnh4jnp6kafxsq"
AVAILABILITY_DOMAIN="YZGa:ME-DUBAI-1-AD-1"
SUBNET_ID="ocid1.subnet.oc1.me-dubai-1.aaaaaaaa76xhs6p3fqv22szxj6d6b5tn4g3s2e77q7chd3ckhcp26hevaotq"
IMAGE_ID="ocid1.image.oc1.me-dubai-1.aaaaaaaam643oym7o66pe5omdc5fqcjwaybj3z23erlvjzotovsdfag5yfla"  # Ubuntu 22.04 Minimal aarch64
SSH_KEY_FILE="$HOME/.ssh/ai-employee-oci.pub"

# === Instance config ===
INSTANCE_NAME="ai-employee-vm"
SHAPE="VM.Standard.A1.Flex"
OCPUS=2
MEMORY_GB=12

# === Retry config ===
RETRY_INTERVAL=60
MAX_RETRIES=1440  # 24 hours of retrying

echo "==========================================="
echo "  OCI Free Tier Instance Creator"
echo "==========================================="
echo "  Region:  me-dubai-1 (UAE East)"
echo "  Shape:   $SHAPE ($OCPUS OCPU, ${MEMORY_GB}GB RAM)"
echo "  Image:   Ubuntu 22.04 Minimal aarch64"
echo "  Retry:   every ${RETRY_INTERVAL}s (max $MAX_RETRIES attempts)"
echo "==========================================="
echo ""

# Validate SSH key exists
if [ ! -f "$SSH_KEY_FILE" ]; then
    echo "ERROR: SSH public key not found at $SSH_KEY_FILE"
    exit 1
fi
SSH_KEY=$(cat "$SSH_KEY_FILE")

for attempt in $(seq 1 $MAX_RETRIES); do
    echo "[Attempt $attempt/$MAX_RETRIES] $(date) — Requesting instance..."

    RESULT=$($OCI compute instance launch \
        --compartment-id "$COMPARTMENT_ID" \
        --availability-domain "$AVAILABILITY_DOMAIN" \
        --display-name "$INSTANCE_NAME" \
        --shape "$SHAPE" \
        --shape-config "{\"ocpus\": $OCPUS, \"memoryInGBs\": $MEMORY_GB}" \
        --image-id "$IMAGE_ID" \
        --subnet-id "$SUBNET_ID" \
        --assign-public-ip true \
        --metadata "{\"ssh_authorized_keys\": \"$SSH_KEY\"}" \
        2>&1) || true

    # Check if instance was created (even if not yet RUNNING)
    if echo "$RESULT" | grep -q '"lifecycle-state"'; then
        STATE=$(echo "$RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['lifecycle-state'])" 2>/dev/null || echo "UNKNOWN")

        if [ "$STATE" = "PROVISIONING" ] || [ "$STATE" = "RUNNING" ]; then
            INSTANCE_ID=$(echo "$RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])" 2>/dev/null)
            echo ""
            echo "==========================================="
            echo "  SUCCESS! Instance created!"
            echo "  State: $STATE"
            echo "  Instance ID: $INSTANCE_ID"
            echo "==========================================="

            # Wait for it to be RUNNING
            echo "Waiting for instance to reach RUNNING state..."
            $OCI compute instance get \
                --instance-id "$INSTANCE_ID" \
                --wait-for-state RUNNING \
                --max-wait-seconds 600 2>/dev/null || true

            # Get the public IP
            PUBLIC_IP=$($OCI compute instance list-vnics \
                --instance-id "$INSTANCE_ID" \
                --query 'data[0]."public-ip"' \
                --raw-output 2>/dev/null) || true

            echo ""
            echo "  Public IP: $PUBLIC_IP"
            echo ""
            echo "  Connect with:"
            echo "    ssh -i ~/.ssh/ai-employee-oci ubuntu@$PUBLIC_IP"
            echo ""
            echo "  Deploy with:"
            echo "    scp -i ~/.ssh/ai-employee-oci -r X:/ai-employee ubuntu@$PUBLIC_IP:~/"
            echo "    ssh -i ~/.ssh/ai-employee-oci ubuntu@$PUBLIC_IP 'bash ~/ai-employee/deploy/cloud-setup.sh'"
            echo ""

            # Save connection info
            echo "$PUBLIC_IP" > "X:/ai-employee/deploy/.vm-ip"
            echo "$INSTANCE_ID" > "X:/ai-employee/deploy/.vm-instance-id"
            echo "Connection info saved to deploy/.vm-ip and deploy/.vm-instance-id"

            exit 0
        fi
    fi

    # Check error type
    if echo "$RESULT" | grep -qi "out of capacity\|out of host capacity\|InternalError"; then
        echo "  Out of capacity — retrying in ${RETRY_INTERVAL}s..."
    elif echo "$RESULT" | grep -qi "LimitExceeded\|limit"; then
        echo "  Limit exceeded — you may already have an A1 instance running."
        echo "  Check: $OCI compute instance list --compartment-id $COMPARTMENT_ID --output table"
        exit 1
    elif echo "$RESULT" | grep -qi "NotAuthorized\|NotAuthenticated"; then
        echo "  Auth error — check your OCI config."
        echo "  $RESULT" | head -10
        exit 1
    else
        echo "  Error: $(echo "$RESULT" | grep -o '"message": "[^"]*"' | head -1)"
        echo "  Retrying in ${RETRY_INTERVAL}s..."
    fi

    sleep $RETRY_INTERVAL
done

echo ""
echo "Max retries ($MAX_RETRIES) reached."
echo "Tips:"
echo "  - Try at 4-6 AM UTC for best availability"
echo "  - Dubai has limited A1 capacity — keep retrying"
exit 1
