variable "source_account_id" {
  description = "AWS Account ID containing CloudWatch Logs"
  type        = string
}

variable "destination_account_id" {
  description = "AWS Account ID containing Lambda"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "lambda_function_name" {
  description = "Name for the Lambda function"
  type        = string
}

variable "log_group_name" {
  description = "CloudWatch Logs group to subscribe to"
  type        = string
}

variable "lambda_runtime" {
  description = "Lambda runtime"
  type        = string
  default     = "python3.12"
}

variable "lambda_timeout" {
  description = "Function timeout in seconds"
  type        = number
  default     = 30
}

variable "lambda_memory" {
  description = "Memory allocation in MB"
  type        = number
  default     = 128
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period in days"
  type        = number
  default     = 7
}

variable "bootstrap_phase" {
  description = "Enable temporary resources during initial setup"
  type        = bool
  default     = false
}
