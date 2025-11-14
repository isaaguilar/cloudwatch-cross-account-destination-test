output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.log_processor.arn
}

output "log_destination_arn" {
  description = "ARN of the CloudWatch Logs destination"
  value       = aws_cloudwatch_log_destination.log_destination.arn
}

output "lambda_role_arn" {
  description = "ARN of the Lambda execution role"
  value       = aws_iam_role.lambda_role.arn
}

