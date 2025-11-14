variable "source_account_id" {
  description = "AWS Account ID containing CloudWatch Logs"
  type        = string
}

variable "destination_account_id" {
  description = "AWS Account ID containing Lambda"
  type        = string
}

variable "log_group_name" {
  description = "CloudWatch Logs group to subscribe to"
  type        = string
}

variable "destination_arn" {
  description = "ARN of the CloudWatch Logs destination in the destination account"
  type        = string
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period in days"
  type        = number
  default     = 7
}
