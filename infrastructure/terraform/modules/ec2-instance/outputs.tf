output "instance_id" {
  value = module.nexusai-module-ec2-appserver.id
}

output "public_ip" {
  value = module.nexusai-module-ec2-appserver.public_ip
}

output "public_dns" {
  value = module.nexusai-module-ec2-appserver.public_dns
}
