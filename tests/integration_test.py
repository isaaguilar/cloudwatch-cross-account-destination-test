"""
Integration test suite for cross-account CloudWatch Logs to Lambda integration.

This test suite:
1. Provisions Terraform infrastructure in both accounts
2. Verifies the integration is working
3. Sends test CloudWatch Logs events
4. Confirms Lambda is triggered
5. Cleans up all resources
"""

import os
import sys
import json
import time
import subprocess
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from terraform_runner import TerraformRunner
from cloudwatch_trigger import CloudWatchTrigger


class IntegrationTestSuite:
    """Main test orchestration class"""

    def __init__(self):
        self.destination_profile = os.getenv(
            "DESTINATION_PROFILE", "destination-account"
        )
        self.source_profile = os.getenv("SOURCE_PROFILE", "source-account")
        self.destination_account_id = os.getenv("DESTINATION_ACCOUNT_ID")
        self.source_account_id = os.getenv("SOURCE_ACCOUNT_ID")
        self.aws_region = os.getenv("AWS_REGION", "us-east-1")
        self.lambda_function_name = "cloudwatch-log-processor"
        self.log_group_name = "/test/cloudwatch-logs"

        self.project_root = Path(__file__).parent.parent
        self.terraform_dest_dir = self.project_root / "terraform" / "destination"
        self.terraform_src_dir = self.project_root / "terraform" / "source"

        self.terraform_dest_runner = TerraformRunner(
            str(self.terraform_dest_dir),
            self.destination_profile,
            self.destination_account_id,
            self.aws_region,
        )

        self.terraform_src_runner = TerraformRunner(
            str(self.terraform_src_dir),
            self.source_profile,
            self.source_account_id,
            self.aws_region,
        )

        self.cloudwatch_trigger = None
        self.destination_arn = None
        # Track overall test result
        self.passed = False
        self._last_exception = None

    def validate_environment(self):
        """Validate required environment variables and AWS profiles"""
        print("Validating environment...")

        if not self.destination_account_id:
            raise ValueError("DESTINATION_ACCOUNT_ID environment variable not set")
        if not self.source_account_id:
            raise ValueError("SOURCE_ACCOUNT_ID environment variable not set")

        # Check AWS profiles exist
        try:
            subprocess.run(
                [
                    "aws",
                    "sts",
                    "get-caller-identity",
                    "--profile",
                    self.destination_profile,
                ],
                capture_output=True,
                check=True,
            )
            print(f"[OK] AWS profile '{self.destination_profile}' validated")
        except subprocess.CalledProcessError:
            raise ValueError(
                f"AWS profile '{self.destination_profile}' not found or not configured"
            )

        try:
            subprocess.run(
                ["aws", "sts", "get-caller-identity", "--profile", self.source_profile],
                capture_output=True,
                check=True,
            )
            print(f"[OK] AWS profile '{self.source_profile}' validated")
        except subprocess.CalledProcessError:
            raise ValueError(
                f"AWS profile '{self.source_profile}' not found or not configured"
            )

    def provision_destination_account(self):
        """Provision infrastructure in destination account"""
        print("\n" + "=" * 70)
        print("PHASE 1: Provisioning Destination Account Infrastructure")
        print("=" * 70)
        print(
            f"Target Account: {self.destination_account_id} (Profile: {self.destination_profile})"
        )
        print(f"Region: {self.aws_region}")
        print(f"Lambda Function: {self.lambda_function_name}")

        # Create terraform.tfvars for destination
        tfvars_content = f"""
source_account_id        = "{self.source_account_id}"
destination_account_id   = "{self.destination_account_id}"
aws_region               = "{self.aws_region}"
lambda_function_name     = "{self.lambda_function_name}"
log_group_name           = "{self.log_group_name}"
lambda_runtime           = "python3.12"
lambda_timeout           = 30
lambda_memory            = 128
log_retention_days       = 7
"""

        tfvars_path = self.terraform_dest_dir / "terraform.tfvars"
        tfvars_path.write_text(tfvars_content)
        print(f"[OK] Created terraform.tfvars for destination account")

        # To work around CloudWatch Logs PutDestination connectivity test (which
        # attempts to deliver a test message during destination creation), we
        # perform a two-step apply:
        # 1) Create bootstrap a unrestricted lambda permission so the
        #    destination connectivity test can invoke the Lambda.
        # 2) Apply Terraform to create destination + bootstrap.
        # 3) Apply Terraform again without the bootstrap flag to
        #    destroy the unrestricted lambda permission.

        # Initialize and apply Terraform (first pass)
        print("\n>>> Initializing Terraform (destination)...")
        self.terraform_dest_runner.init()

        print("\n>>> Planning Terraform changes (destination)...")
        self.terraform_dest_runner.plan()

        print(
            "\n>>> Applying Terraform (destination) (step 1: with temp permission)..."
        )
        self.terraform_dest_runner.apply()

        self.terraform_dest_runner.bootstrap_phase = False

        # After destination exists, remove the temporary permission and apply
        # again so the scoped permission (which references the destination ARN)
        # can be created and the unrestricted permission destroyed.
        print(
            "\n>>> Removing temporary unrestricted permission and finalizing permissions..."
        )

        print("\n>>> Planning Terraform changes (destination) (step 2: finalize)...")
        self.terraform_dest_runner.plan()

        print("\n>>> Applying Terraform (destination) (step 2: finalize)...")
        self.terraform_dest_runner.apply()

        # Get outputs
        print("\n>>> Retrieving Terraform outputs...")
        outputs = self.terraform_dest_runner.get_outputs()
        self.destination_arn = outputs.get("log_destination_arn")
        print(f"[OK] CloudWatch Logs destination ARN: {self.destination_arn}")
        print(f"[OK] Lambda function ARN: {outputs.get('lambda_function_arn')}")

    def provision_source_account(self):
        """Provision infrastructure in source account"""
        print("\n" + "=" * 70)
        print("PHASE 2: Provisioning Source Account Infrastructure")
        print("=" * 70)
        print(
            f"Target Account: {self.source_account_id} (Profile: {self.source_profile})"
        )
        print(f"Region: {self.aws_region}")
        print(f"Log Group: {self.log_group_name}")

        if not self.destination_arn:
            raise ValueError("Destination ARN not obtained from Phase 1")

        # Create terraform.tfvars for source
        tfvars_content = f"""
source_account_id      = "{self.source_account_id}"
destination_account_id = "{self.destination_account_id}"
log_group_name         = "{self.log_group_name}"
destination_arn        = "{self.destination_arn}"
log_retention_days     = 7
"""

        tfvars_path = self.terraform_src_dir / "terraform.tfvars"
        tfvars_path.write_text(tfvars_content)
        print("[OK] Created terraform.tfvars for source account")

        # Initialize and apply Terraform
        print("\n>>> Initializing Terraform (source)...")
        self.terraform_src_runner.init()

        print("\n>>> Planning Terraform changes (source)...")
        self.terraform_src_runner.plan()

        print("\n>>> Applying Terraform (source)...")
        self.terraform_src_runner.apply()

        print("[OK] Source account infrastructure provisioned")

        # Get outputs
        print("\n>>> Retrieving Terraform outputs...")
        outputs = self.terraform_src_runner.get_outputs()
        print(f"[OK] Log group name: {outputs.get('log_group_name')}")
        print(f"[OK] Subscription filter: {outputs.get('subscription_filter_name')}")

    def test_integration(self):
        """Test the integration"""
        print("\n" + "=" * 70)
        print("PHASE 3: Integration Testing")
        print("=" * 70)

        # Initialize CloudWatch trigger
        self.cloudwatch_trigger = CloudWatchTrigger(
            self.source_profile,
            self.aws_region,
            self.lambda_function_name,
            self.destination_profile,
        )

        # Verify Lambda function exists
        print("Verifying Lambda function...")
        if not self.cloudwatch_trigger.verify_lambda_exists():
            raise RuntimeError("Lambda function not found")
        print("[OK] Lambda function exists")

        # Verify CloudWatch Logs destination exists
        print("Verifying CloudWatch Logs destination...")
        if not self.cloudwatch_trigger.verify_destination_exists(self.destination_arn):
            raise RuntimeError("CloudWatch Logs destination not found")
        print("[OK] CloudWatch Logs destination exists")

    def test_lambda_trigger(self):
        """Test Lambda triggering via CloudWatch Logs"""
        print("\n" + "=" * 70)
        print("PHASE 4: Lambda Trigger Testing")
        print("=" * 70)

        if not self.cloudwatch_trigger:
            raise RuntimeError("CloudWatch trigger not initialized")

        # Send test log events
        print("Sending test log events...")

        # Record a start timestamp (ms) so we can poll the Lambda's log group
        # for new entries that appear after the test events are sent.
        start_time_ms = int(time.time() * 1000)

        self.cloudwatch_trigger.put_test_logs(self.log_group_name)
        print("[OK] Test logs sent to CloudWatch Logs group")

        # Wait a short while for delivery
        print("Waiting for Lambda to process logs...")
        time.sleep(5)

        # Check Lambda invocation by polling the Lambda's CloudWatch Logs
        print("Checking Lambda invocation via CloudWatch Logs...")
        lambda_log_group = f"/aws/lambda/{self.lambda_function_name}"

        invoked = self.cloudwatch_trigger.wait_for_lambda_log_invocation(
            lambda_log_group, start_time_ms, timeout_seconds=60
        )

        if invoked:
            print("[OK] Lambda invocation detected via CloudWatch Logs")
        else:
            print(
                "[WARN] No Lambda log events detected (confidence low); consider increasing timeouts or using a longer-running test"
            )
            raise RuntimeError("No Lambda log events detected")

    def cleanup(self):
        """Clean up all resources"""
        print("\n" + "=" * 70)
        print("CLEANUP: Destroying Infrastructure")
        print("=" * 70)

        try:
            print("\n>>> Destroying source account infrastructure...")
            self.terraform_src_runner.destroy()
            print("[OK] Source account infrastructure destroyed")
        except Exception as e:
            print(f"[WARN] Error destroying source account: {e}")

        try:
            print("\n>>> Destroying destination account infrastructure...")
            self.terraform_dest_runner.destroy()
            print("[OK] Destination account infrastructure destroyed")
        except Exception as e:
            print(f"[WARN] Error destroying destination account: {e}")

    def run(self):
        """Run the complete test suite"""
        try:
            print("\n" + "=" * 70)
            print("Cross-Account CloudWatch Logs to Lambda Integration Test")
            print("=" * 70)

            self.validate_environment()
            self.provision_destination_account()
            self.provision_source_account()
            self.test_integration()
            self.test_lambda_trigger()
            # Mark success before cleanup
            self.passed = True

        except Exception as e:
            # Record exception and mark as failed; cleanup happens in finally
            self._last_exception = e
            self.passed = False
            print(f"\n[ERROR] Test suite failed: {e}")
            print("Attempting cleanup...")

        finally:
            # Always try to cleanup. Do not raise from cleanup; we want to
            # surface the original test result as the final line.
            try:
                self.cleanup()
            except Exception as cleanup_exc:
                print(f"[WARN] Cleanup encountered an error: {cleanup_exc}")

            # Final one-line summary for CI readability
            print("\n" + "=" * 70)
            if self.passed:
                print("TEST PASSED")
            else:
                msg = (
                    str(self._last_exception)
                    if self._last_exception is not None
                    else "Unknown failure"
                )
                print(f"TEST FAILED: {msg}")
            print("=" * 70)

            # Exit with appropriate code for CI
            sys.exit(0 if self.passed else 1)


if __name__ == "__main__":
    test_suite = IntegrationTestSuite()
    test_suite.run()
