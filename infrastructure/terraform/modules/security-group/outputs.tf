output "ec2_sg_id" {
  value = module.nexusai-module-sg-app.security_group_id
}

output "k3s_sg_id" {
  value = module.nexusai-module-sg-k3s.security_group_id
}
