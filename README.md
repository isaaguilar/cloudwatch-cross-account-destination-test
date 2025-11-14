# Cross-Account CloudWatch Logs to Lambda Integration

This project sets up infrastructure to trigger a Lambda function in one AWS account via CloudWatch Logs from another AWS account.

## Prerequisites

- Python 3.13+ (automatically managed by uv)
- Terraform 1.0+
- AWS CLI configured with two profiles for cross-account access
- Two AWS accounts (source and destination)

## Setup

### 1. Install Dependencies

The project uses `uv` for Python dependency management:

```bash
# Create virtual environment
uv venv

# Install dependencies
uv sync
```

### 2. Configure AWS Profiles

Set up two AWS profiles in your `~/.aws/config`:

```ini
[profile destination-account]
region = us-east-1
role_arn = arn:aws:iam::DESTINATION_ACCOUNT_ID:role/YourRole
source_profile = default

[profile source-account]
region = us-east-1
role_arn = arn:aws:iam::SOURCE_ACCOUNT_ID:role/YourRole
source_profile = default
```

### 3. Set Environment Variables

Before running tests, set:

```bash
export DESTINATION_ACCOUNT_ID="<DESTINATION_ACCOUNT_ID>"
export SOURCE_ACCOUNT_ID="<SOURCE_ACCOUNT_ID>"
export DESTINATION_PROFILE="destination-account"  # Optional, defaults to "destination-account"
export SOURCE_PROFILE="source-account"            # Optional, defaults to "source-account"
export AWS_REGION="us-east-1"                      # Optional, defaults to "us-east-1"
```

## Running Tests

### Using the Test Runner Script

The easiest way to run tests is using the provided script:

```bash
./run_tests.sh
```

This script will:
1. Activate the virtual environment
2. Validate environment variables
3. Display configuration
4. Run the integration test suite

### Manual Test Execution

Alternatively, activate the virtual environment and run manually:

```bash
source .venv/bin/activate
python tests/integration_test.py
```

## Test Execution Flow

The integration test suite performs the following steps:

1. **Environment Validation**
   - Checks required environment variables
   - Validates AWS profiles are configured and accessible

2. **Destination Account Setup**
   - Creates Lambda execution role
   - Deploys Lambda function (Python 3.12 runtime)
   - Sets up CloudWatch Logs destination with cross-account policy

3. **Source Account Setup**
   - Creates CloudWatch Logs group
   - Creates subscription filter to forward logs to destination account

4. **Integration Testing**
   - Verifies Lambda function exists
   - Verifies CloudWatch Logs destination exists
   - Verifies subscription filter is properly configured

5. **Lambda Trigger Testing**
   - Sends test log events to source account
   - Waits for Lambda to process logs
   - Checks CloudWatch metrics for Lambda invocations

6. **Cleanup**
   - Destroys all Terraform-managed resources in source account
   - Destroys all Terraform-managed resources in destination account

## Virtual Environment

The project uses Python's virtual environment (`.venv`) managed by `uv`. To manually activate it:

```bash
source .venv/bin/activate
```

To deactivate:

```bash
deactivate
```

## Project Structure

```
.
├── terraform/
│   ├── destination/         # Lambda host account Terraform
│   └── source/              # Logs source account Terraform
├── lambda_function/
│   └── index.py             # Lambda handler code
├── tests/
│   ├── integration_test.py  # Main test orchestration
│   ├── terraform_runner.py  # Terraform execution wrapper
│   └── cloudwatch_trigger.py # CloudWatch event injection
├── .venv/                   # Python virtual environment
├── run_tests.sh             # Test runner script
└── AGENT_INSTRUCTIONS.md    # Detailed setup instructions
```

## Troubleshooting

### "AWS profile not found" Error

Ensure your AWS profiles are configured in `~/.aws/config` and `~/.aws/credentials`.

### Terraform state errors

If Terraform state becomes corrupted, you can manually destroy resources:

```bash
cd terraform/destination
terraform destroy
cd ../source
terraform destroy
```

### Import errors in tests

Ensure the virtual environment is activated and dependencies are installed:

```bash
uv sync
source .venv/bin/activate
```

## Additional Resources

- See `AGENT_INSTRUCTIONS.md` for comprehensive setup documentation
- Terraform files contain detailed comments about resource configuration
- Test files include logging for debugging integration issues
