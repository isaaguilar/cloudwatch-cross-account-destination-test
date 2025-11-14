resource "aws_iam_role" "lambda_role" {
  name = "${var.lambda_function_name}-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role" "destination_role" {
  name = "${var.lambda_function_name}-destination-role"
  # Restrict the role so only the CloudWatch Logs service acting on behalf of
  # the configured source account can assume it. This uses the aws:SourceAccount
  # condition to limit which AWS account's logs may cause the assume-role action.
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "logs.amazonaws.com"
        }
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = [
              # var.source_account_id,
              var.destination_account_id
            ]
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "destination_role_policy" {
  name = "${var.lambda_function_name}-destination-policy"
  role = aws_iam_role.destination_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = "arn:aws:lambda:${var.aws_region}:${var.destination_account_id}:function/${var.lambda_function_name}"
      }
    ]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.lambda_function_name}-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}
