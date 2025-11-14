"""
CloudWatch Logs event injection and verification for testing.
"""

import time
from datetime import datetime
import boto3


class CloudWatchTrigger:
    """Inject test events and verify Lambda invocation"""

    def __init__(
        self, source_profile, aws_region, lambda_function_name, destination_profile
    ):
        """Initialize with AWS clients"""
        # Source account client for putting logs
        session_source = boto3.Session(
            profile_name=source_profile, region_name=aws_region
        )
        self.logs_client = session_source.client("logs")

        # Destination account client for Lambda
        session_dest = boto3.Session(
            profile_name=destination_profile, region_name=aws_region
        )
        self.lambda_client = session_dest.client("lambda")
        # CloudWatch (metrics) client for invocation metrics
        self.cloudwatch_client = session_dest.client("cloudwatch")
        # Logs client in destination account for inspecting destinations and Lambda logs
        self.logs_dest_client = session_dest.client("logs")

        self.lambda_function_name = lambda_function_name
        self.aws_region = aws_region

    def verify_lambda_exists(self):
        """Verify Lambda function exists"""
        try:
            self.lambda_client.get_function(FunctionName=self.lambda_function_name)
            return True
        except self.lambda_client.exceptions.ResourceNotFoundException:
            return False

    def verify_destination_exists(self, destination_arn):
        """Verify CloudWatch Logs destination exists"""
        try:
            destinations = self.logs_dest_client.describe_destinations()
            for dest in destinations.get("destinations", []):
                if dest["arn"] == destination_arn:
                    return True
            return False
        except Exception as e:
            print(f"Error verifying destination: {e}")
            return False

    def put_test_logs(self, log_group_name, log_stream_name="test-stream"):
        """Put test log events to CloudWatch Logs"""
        try:
            # Create log stream if it doesn't exist
            try:
                self.logs_client.create_log_stream(
                    logGroupName=log_group_name, logStreamName=log_stream_name
                )
            except self.logs_client.exceptions.ResourceAlreadyExistsException:
                pass

            # Put test log events
            test_messages = [
                "Test log message 1",
                "Test log message 2",
                "Integration test event from Lambda trigger",
            ]

            events = [
                {"timestamp": int(time.time() * 1000), "message": msg}
                for msg in test_messages
            ]

            self.logs_client.put_log_events(
                logGroupName=log_group_name,
                logStreamName=log_stream_name,
                logEvents=events,
            )

            return True
        except Exception as e:
            print(f"Error putting test logs: {e}")
            return False

    def get_lambda_invocations(self, minutes=5):
        """Check CloudWatch metrics for Lambda invocations"""
        try:
            end_time = datetime.utcnow()
            start_time = datetime.fromtimestamp(
                datetime.utcnow().timestamp() - (minutes * 60)
            )

            response = self.cloudwatch_client.get_metric_statistics(
                Namespace="AWS/Lambda",
                MetricName="Invocations",
                Dimensions=[
                    {"Name": "FunctionName", "Value": self.lambda_function_name}
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=60,
                Statistics=["Sum"],
            )

            # Sum up all invocations
            total_invocations = sum(
                int(datapoint["Sum"]) for datapoint in response["Datapoints"]
            )

            return total_invocations
        except Exception as e:
            print(f"Error getting Lambda invocations: {e}")
            return 0

    def wait_for_lambda_log_invocation(
        self, log_group_name, start_time_ms, timeout_seconds=60, poll_interval=3
    ):
        """Poll the Lambda's CloudWatch Logs log group for any log events after start_time_ms.

        Uses FilterLogEvents to look for evidence that the Lambda executed and wrote logs.
        start_time_ms is milliseconds since epoch.
        """
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            try:
                resp = self.logs_dest_client.filter_log_events(
                    logGroupName=log_group_name,
                    startTime=start_time_ms,
                    limit=1,
                )
                if resp.get("events"):
                    return True
            except Exception:
                # Swallow and retry — eventual consistency or missing log group is possible
                pass
            time.sleep(poll_interval)
        return False
