import json
import gzip
import base64
from datetime import datetime


def _extract_logs(event):
    """Extract the uncompressed JSON payload from a CloudWatch Logs event."""
    try:
        compressed_payload = base64.b64decode(event["awslogs"]["data"])
        uncompressed = gzip.decompress(compressed_payload)
        return json.loads(uncompressed)
    except Exception:
        # If the event is not the wrapped CloudWatch logs format, just return it.
        return event


def lambda_handler(event, context):
    """Process CloudWatch Logs events. No external side effects (S3 removed).

    The function extracts the CW Logs payload and returns success. It
    intentionally does not write to external services; the test harness
    will detect invocations by polling the Lambda's CloudWatch Logs.
    """
    payload = _extract_logs(event)

    # Log the payload so that CloudWatch Logs contains evidence of the
    # invocation; the tests poll these logs in the destination account.
    print(json.dumps({"invoked_at": datetime.utcnow().isoformat(), "payload": payload}))

    return {"statusCode": 200, "body": "Lambda triggered successfully"}
