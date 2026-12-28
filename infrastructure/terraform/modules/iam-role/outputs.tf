output "instance_profile_name" {
  value = aws_iam_instance_profile.profile.name
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}

output "ec2_role_name" {
  value = aws_iam_role.ec2_role.name
}
