data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/../../lambda_function/index.py"
  output_path = "${path.module}/lambda_function.zip"
}

resource "aws_lambda_function" "log_processor" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = var.lambda_function_name
  role             = aws_iam_role.lambda_role.arn
  handler          = "index.lambda_handler"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  runtime          = var.lambda_runtime
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory
}

resource "aws_lambda_permission" "allow_cloudwatch_logs" {
  statement_id  = "AllowExecutionFromCloudWatchSourceAccount"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.log_processor.function_name
  principal     = "logs.amazonaws.com"
  source_arn    = "arn:aws:logs:${var.aws_region}:${var.source_account_id}:log-group:*"
}

resource "aws_lambda_permission" "aws_cloudwatch_log_destination_bootstrap" {
  count         = var.bootstrap_phase ? 1 : 0
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.log_processor.function_name
  principal     = "logs.amazonaws.com"
}

## Designated Subscriptions:
## If a log group subscription filter points to an aws_cloudwatch_log_destination,
## the Lambda permission must allow the CloudWatch Logs service principal
## (logs.amazonaws.com) to invoke the function with the destination ARN as sourceArn.
##
# resource "aws_lambda_permission" "allow_cloudwatch_logs_destination_arn" {
#   statement_id  = "AllowExecutionFromCloudWatchDestinationArn"
#   action        = "lambda:InvokeFunction"
#   function_name = aws_lambda_function.log_processor.function_name
#   principal     = "logs.amazonaws.com"
#   source_arn    = aws_cloudwatch_log_destination.log_destination.arn
#   depends_on    = [aws_cloudwatch_log_destination.log_destination]
# }



