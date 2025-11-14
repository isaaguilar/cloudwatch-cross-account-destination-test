# Agent Instructions: Cross-Account CloudWatch Logs to Lambda

## Overview
This project creates infrastructure-as-code using Terraform to set up a Lambda function that is triggered by CloudWatch Logs from another AWS account.

## Architecture Summary
- **Source Account**: Contains CloudWatch Logs that will trigger the Lambda
- **Destination Account**: Contains the Lambda function and resources
- **Integration**: Cross-account permissions via IAM roles and resource policies

## Terraform Deliverables

### 1. **Lambda Function Setup**
   - Create a Lambda function in the destination account
   - Configure IAM role with minimal permissions to accept logs from source account
   - Lambda function simply returns HTTP 200 with a body stating it was triggered
   - Lambda function does NOT write logs to CloudWatch for debugging
   - Set function timeout to 30 seconds (minimal) and memory to 128 MB
   - Define Lambda environment variables if needed

### 2. **CloudWatch Logs Destination**
   - Create a CloudWatch Logs destination in the destination account
   - Attach resource policy allowing source account to write logs
   - Configure destination policy to forward logs to Lambda

### 3. **Lambda Permission**
   - Grant CloudWatch Logs permission to invoke Lambda
   - Restrict permission to logs from the source account

### 4. **IAM Roles & Policies**
   - **Lambda Execution Role**: Minimal permissions to accept CloudWatch Logs events
   - **Cross-Account Policy**: Allow source account to use destination resources

### 5. **Source Account Configuration (Optional)**
   - Subscription filter in source account
   - CloudWatch Logs group configuration
   - Log retention settings

## Key Terraform Resources

```hcl
# Primary resources to create:
- aws_lambda_function
- aws_iam_role (lambda execution role)
- aws_iam_role_policy
- aws_cloudwatch_log_destination
- aws_cloudwatch_log_destination_policy
- aws_lambda_permission
- aws_cloudwatch_log_group (optional)
```

## Configuration Variables

### Required Variables
- `source_account_id`: AWS Account ID containing CloudWatch Logs
- `destination_account_id`: AWS Account ID containing Lambda
- `lambda_function_name`: Name for the Lambda function
- `log_group_name`: CloudWatch Logs group to subscribe to

### Optional Variables
- `lambda_runtime`: Lambda runtime (default: python3.12)
- `lambda_timeout`: Function timeout in seconds (default: 30)
- `lambda_memory`: Memory allocation in MB (default: 128)
- `log_retention_days`: CloudWatch Logs retention period

## Step-by-Step Implementation Plan

### Terraform Execution by Account

This project requires Terraform configuration in TWO separate AWS accounts. Each account has distinct responsibilities and must be deployed independently.

#### Destination Account (Lambda Host Account)
This account contains the Lambda function and CloudWatch Logs destination that receives and processes logs from the source account.

**Terraform files to execute:**
- `terraform/destination/main.tf` - Lambda function and destination resources
- `terraform/destination/lambda_role.tf` - IAM role for Lambda execution
- `terraform/destination/cloudwatch.tf` - CloudWatch Logs destination setup
- `terraform/destination/permissions.tf` - Resource policy allowing source account access
- `terraform/destination/variables.tf` - Variable definitions
- `terraform/destination/outputs.tf` - Output values for reference

**Execution command:**
```bash
cd terraform/destination
terraform plan
terraform apply
```

#### Source Account (Logs Origin Account)
This account contains the CloudWatch Logs group that will send logs to the destination account's Lambda function.

**Terraform files to execute:**
- `terraform/source/main.tf` - Subscription filter configuration
- `terraform/source/variables.tf` - Variable definitions
- `terraform/source/outputs.tf` - Output values

**Execution command:**
```bash
cd terraform/source
terraform plan
terraform apply
```

### Implementation Phases

1. **Phase 1: Destination Account Setup**
   - Create Lambda execution IAM role
   - Create Lambda function (Python handler returning 200 response)
   - Add minimal CloudWatch Logs destination permissions

2. **Phase 2: Destination Account Permissions**
   - Create CloudWatch Logs destination in destination account
   - Add resource policy allowing source account access
   - Configure destination policy to route logs to Lambda

3. **Phase 3: Source Account Subscription**
   - Create subscription filter in source account
   - Configure filter to send logs to destination account's CloudWatch Logs destination

4. **Phase 4: Testing & Validation**
   - Send test logs from source account
   - Verify Lambda is triggered
   - Confirm Lambda returns 200 response

## Security Considerations
- Use least privilege IAM policies
- Restrict cross-account access to specific source account
- Enable CloudTrail logging for audit trail
- Use KMS encryption for sensitive logs (optional)
- Implement resource-based policies carefully

## File Structure
```
.
├── terraform/
│   ├── destination/          # Terraform for Lambda host account
│   │   ├── main.tf           # Primary Lambda and destination resources
│   │   ├── lambda_role.tf    # IAM role for Lambda execution
│   │   ├── cloudwatch.tf     # CloudWatch Logs destination setup
│   │   ├── permissions.tf    # Cross-account permissions
│   │   ├── variables.tf      # Variable definitions
│   │   ├── outputs.tf        # Output values
│   │   └── terraform.tfvars  # Variable values (not in repo)
│   ├── source/               # Terraform for logs source account
│   │   ├── main.tf           # Subscription filter configuration
│   │   ├── variables.tf      # Variable definitions
│   │   ├── outputs.tf        # Output values
│   │   └── terraform.tfvars  # Variable values (not in repo)
├── lambda_function/
│   └── index.py              # Lambda handler code (Python)
└── AGENT_INSTRUCTIONS.md
```

## Lambda Function Details

The Lambda handler is a simple Python function that acknowledges receipt of CloudWatch Logs:

```python
def lambda_handler(event, context):
    return {
        'statusCode': 200,
        'body': 'Lambda triggered successfully'
    }
```

Key requirements:
- Returns HTTP 200 status code
- Returns body indicating trigger was received
- Does not write to CloudWatch Logs
- No complex processing required
- Minimal execution time and memory usage

## Test Suite

A comprehensive test suite is included to validate the entire cross-account CloudWatch Logs to Lambda integration. The test suite automates the complete workflow: provisioning infrastructure, triggering Lambda via CloudWatch Logs, and cleaning up resources.

### Test Configuration

The test suite uses AWS profiles for account configuration, allowing flexible credential management. Configure the following environment variables before running tests:

```bash
# AWS Profile / Account Configuration (replace placeholders with your values)
export DESTINATION_PROFILE="<DESTINATION_AWS_PROFILE>"  # AWS CLI profile for Lambda host account
export SOURCE_PROFILE="<SOURCE_AWS_PROFILE>"            # AWS CLI profile for logs source account
export DESTINATION_ACCOUNT_ID="<DESTINATION_ACCOUNT_ID>"      # AWS Account ID for Lambda
export SOURCE_ACCOUNT_ID="<SOURCE_ACCOUNT_ID>"           # AWS Account ID for CloudWatch Logs
export AWS_REGION="us-east-1"                     # AWS region for deployment
```

### Test Execution

Run the complete test suite:

```bash
python tests/integration_test.py
```

### Test Workflow

The test suite performs the following steps:

1. **Infrastructure Provisioning**
   - Apply Terraform in destination account (Lambda and CloudWatch Logs destination)
   - Apply Terraform in source account (CloudWatch Logs group and subscription filter)

2. **Integration Testing**
   - Verify Lambda function is deployed and accessible
   - Verify CloudWatch Logs destination is created
   - Verify subscription filter is configured

3. **Trigger Testing**
   - Send test log events to source account CloudWatch Logs group
   - Verify Lambda function is invoked
   - Check Lambda execution logs for successful execution

4. **Cleanup**
   - Destroy all Terraform-managed resources in source account
   - Destroy all Terraform-managed resources in destination account
   - Clean up temporary test files

### Test Features

- **Idempotent**: Can be run multiple times safely
- **Account-Aware**: Uses AWS profiles to target correct accounts
- **Self-Contained**: Provisions and destroys all test infrastructure
- **Verbose Logging**: Provides detailed output of each test step
- **Error Handling**: Rolls back infrastructure on test failure

### Test Structure

```
tests/
├── integration_test.py      # Main test orchestration
├── terraform_runner.py      # Terraform execution wrapper
└── cloudwatch_trigger.py    # CloudWatch Logs event injection
```

## Next Steps
1. Configure AWS profiles and environment variables as described in Test Configuration
2. Run the test suite: `python tests/integration_test.py`
3. For manual deployment:
   - Deploy Destination Account Terraform first
   - Navigate to `terraform/destination`
   - Set up `terraform.tfvars` with destination account values
   - Run `terraform apply`
4. Note the CloudWatch Logs destination ARN from outputs
5. Deploy Source Account Terraform
   - Navigate to `terraform/source`
   - Set up `terraform.tfvars` with source account values and destination ARN
   - Run `terraform apply`
