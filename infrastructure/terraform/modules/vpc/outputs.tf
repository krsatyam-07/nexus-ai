output "vpc_id" {
  value = module.nexusai-module-vpc-main.vpc_id
}

output "public_subnet_id" {
  value = module.nexusai-module-vpc-main.public_subnets[0]
}

output "private_subnet_id" {
  value = module.nexusai-module-vpc-main.private_subnets[0]
}
