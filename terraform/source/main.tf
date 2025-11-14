resource "aws_cloudwatch_log_group" "source_log_group" {
  name              = var.log_group_name
  retention_in_days = var.log_retention_days
}

resource "aws_cloudwatch_log_subscription_filter" "forward_to_destination" {
  name            = "${var.log_group_name}-to-lambda"
  log_group_name  = aws_cloudwatch_log_group.source_log_group.name
  filter_pattern  = ""
  destination_arn = var.destination_arn
}
