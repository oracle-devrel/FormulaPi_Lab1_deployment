terraform {
  required_providers {
    null = { source = "hashicorp/null" }
  }
}
variable "environment" {
  type      = map(string)
  sensitive = true
}
variable "create_command" { type = string }
resource "null_resource" "configure" {
  provisioner "local-exec" {
    command     = var.create_command
    environment = var.environment
    interpreter = ["/bin/bash", "-c"]
  }
}
