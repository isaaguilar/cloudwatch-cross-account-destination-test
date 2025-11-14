"""
Terraform execution wrapper for managing infrastructure provisioning and destruction.
"""

import subprocess
import json
import os
from pathlib import Path


class TerraformRunner:
    """Wrapper for executing Terraform commands"""

    def __init__(self, terraform_dir, aws_profile, account_id, aws_region):
        self.terraform_dir = terraform_dir
        self.aws_profile = aws_profile
        self.account_id = account_id
        self.aws_region = aws_region
        self.bootstrap_phase = True

    def _run_command(self, command, check=True):
        """Run a shell command with AWS profile environment variables, streaming output"""
        env = os.environ.copy()
        env["AWS_PROFILE"] = self.aws_profile
        env["AWS_REGION"] = self.aws_region
        env["TF_VAR_bootstrap_phase"] = "true" if self.bootstrap_phase else "false"

        print(f"[EXEC] {' '.join(command)}")

        # Stream output in real-time instead of capturing it
        result = subprocess.run(
            command,
            cwd=self.terraform_dir,
            env=env,
            check=check,
        )

        return result

    def init(self):
        """Initialize Terraform"""
        print(f"Initializing Terraform in {self.terraform_dir}")
        self._run_command(["terraform", "init"])

    def plan(self):
        """Run Terraform plan"""
        print(f"Planning Terraform changes in {self.terraform_dir}")
        self._run_command(["terraform", "plan", "-out=tfplan"])

    def apply(self):
        """Apply Terraform changes"""
        print(f"Applying Terraform in {self.terraform_dir}")
        self._run_command(["terraform", "apply", "-auto-approve", "tfplan"])

    def destroy(self):
        """Destroy Terraform infrastructure"""
        print(f"Destroying Terraform infrastructure in {self.terraform_dir}")
        self._run_command(
            ["terraform", "destroy", "-auto-approve", "-var-file=terraform.tfvars"]
        )

    def get_outputs(self):
        """Get Terraform outputs as dictionary"""
        env = os.environ.copy()
        env["AWS_PROFILE"] = self.aws_profile
        env["AWS_REGION"] = self.aws_region

        result = subprocess.run(
            ["terraform", "output", "-json"],
            cwd=self.terraform_dir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode == 0 and result.stdout:
            outputs = json.loads(result.stdout)
            # Extract values from Terraform output format
            return {k: v.get("value") for k, v in outputs.items()}

        return {}
