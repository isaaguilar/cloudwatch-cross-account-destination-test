output "log_group_name" {
  description = "Name of the CloudWatch Logs group"
  value       = aws_cloudwatch_log_group.source_log_group.name
}

output "log_group_arn" {
  description = "ARN of the CloudWatch Logs group"
  value       = aws_cloudwatch_log_group.source_log_group.arn
}

output "subscription_filter_name" {
  description = "Name of the subscription filter"
  value       = aws_cloudwatch_log_subscription_filter.forward_to_destination.name
}
