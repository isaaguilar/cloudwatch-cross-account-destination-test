#!/bin/bash
# Test runner script that activates the virtual environment and runs integration tests

set -e
unset AWS_PROFILE AWS_DEFAULT_PROFILE AWS_REGION AWS_DEFAULT_REGION \
      AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_SECURITY_TOKEN


# Get the project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

# Activate virtual environment
source "$PROJECT_ROOT/.venv/bin/activate"

# Check required environment variables
if [ -z "$DESTINATION_ACCOUNT_ID" ]; then
    echo "Error: DESTINATION_ACCOUNT_ID environment variable not set"
    exit 1
fi

if [ -z "$SOURCE_ACCOUNT_ID" ]; then
    echo "Error: SOURCE_ACCOUNT_ID environment variable not set"
    exit 1
fi

# Set defaults for profiles and region if not set
export DESTINATION_PROFILE="${DESTINATION_PROFILE:-destination-account}"
export SOURCE_PROFILE="${SOURCE_PROFILE:-source-account}"
export AWS_REGION="${AWS_REGION:-us-east-1}"

echo "Configuration:"
echo "  Destination Account: $DESTINATION_ACCOUNT_ID (Profile: $DESTINATION_PROFILE)"
echo "  Source Account: $SOURCE_ACCOUNT_ID (Profile: $SOURCE_PROFILE)"
echo "  AWS Region: $AWS_REGION"
echo ""

# Run the integration test
python "$PROJECT_ROOT/tests/integration_test.py"
