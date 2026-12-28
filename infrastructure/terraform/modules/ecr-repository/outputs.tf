output "registry_url" {
  value = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${data.aws_region.current.region}.amazonaws.com"
}

output "repo_names" {
  value = local.repos
}

output "repository_urls" {
  value = { for k, repo in module.nexusai-module-ecr-repository : k => repo.repository_url }
}
