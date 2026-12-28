# SNS topic for infra alarms
resource "aws_sns_topic" "alerts" {
  name = "NexusAI-${var.environment}-sns-InfraAlerts"
  tags = { Name = "NexusAI-${var.environment}-sns-InfraAlerts", Application = "NexusAI" }
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

#Native AWS Budget resource (no external module needed)
resource "aws_budgets_budget" "monthly_cost" {
  name         = "NexusAI-${var.environment}-budget-MonthlyCost"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }
}

# CloudWatch metric-alarm submodule (This one IS valid and will work)
module "nexusai-module-cw-ec2highcpu" {
  source  = "terraform-aws-modules/cloudwatch/aws//modules/metric-alarm"
  version = "~> 5.4"

  alarm_name          = "NexusAI-${var.environment}-cw-EC2HighCPU"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/EC2"
  period              = 300
  statistic           = "Average"
  threshold           = 85
  alarm_actions       = [aws_sns_topic.alerts.arn]
  # Keep the instance count plan-time known; the EC2 instance ID is unknown
  # until apply, but is valid as an alarm dimension value.
  create_metric_alarm = true

  dimensions = {
    InstanceId = var.ec2_instance_id
  }
}
