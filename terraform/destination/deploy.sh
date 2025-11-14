#!/usr/bin/env bash
# terraform/destination/deploy.sh
# Simple wrapper to apply the destination Terraform with a temporary permissive
# lambda permission file to satisfy the PutDestination connectivity test.
# This mirrors the same two-step flow used by the test harness.

set -euo pipefail
# Require PROFILE (AWS CLI profile) to be set by the caller to avoid leaking defaults
: ${PROFILE:?Need PROFILE (AWS CLI profile for destination account)}
: ${REGION:=us-east-1}
DEST_DIR=$(cd $(dirname "$0") && pwd)

echo "Running two-step Terraform flow in ${DEST_DIR} (profile=${PROFILE} region=${REGION})"

export AWS_PROFILE=$PROFILE
export AWS_REGION=$REGION

echo "Initializing Terraform..."
terraform -chdir="${DEST_DIR}" init -input=false

echo "Planning (first pass)..."
terraform -chdir="${DEST_DIR}" plan -out=tfplan -input=false -var-file terraform.tfvars -var bootstrap_phase=true

echo "Applying (first pass)..."
terraform -chdir="${DEST_DIR}" apply -auto-approve tfplan

echo "Planning (second pass)..."
terraform -chdir="${DEST_DIR}" plan -out=tfplan -var-file terraform.tfvars -input=false

echo "Applying (second pass)..."
terraform -chdir="${DEST_DIR}" apply -auto-approve tfplan

echo "Destination applied. Run 'terraform output' to inspect outputs."
