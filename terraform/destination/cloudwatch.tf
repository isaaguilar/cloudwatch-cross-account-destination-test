resource "aws_cloudwatch_log_destination" "log_destination" {
  name       = "${var.lambda_function_name}-destination"
  role_arn   = aws_iam_role.destination_role.arn
  target_arn = aws_lambda_function.log_processor.arn
}

resource "aws_cloudwatch_log_destination_policy" "log_destination_policy" {
  destination_name = aws_cloudwatch_log_destination.log_destination.name
  access_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = [
            var.source_account_id
          ]
        }
        Action   = "logs:PutSubscriptionFilter"
        Resource = aws_cloudwatch_log_destination.log_destination.arn
      }
    ]
  })
}

resource "aws_cloudwatch_log_group" "log_group" {
  name              = "/aws/lambda/${var.lambda_function_name}"
  retention_in_days = var.log_retention_days
}
