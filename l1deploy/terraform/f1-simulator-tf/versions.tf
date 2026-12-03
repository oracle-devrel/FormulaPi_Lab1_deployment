terraform {
  required_version = ">= 1.5.7, < 1.6.0"
  required_providers {
    oci    = { source = "oracle/oci", version = "9.15.0" }
    random = { source = "hashicorp/random", version = "3.7.2" }
    local  = { source = "hashicorp/local", version = "2.5.3" }
    tls    = { source = "hashicorp/tls", version = "4.1.0" }
    null   = { source = "hashicorp/null", version = "3.2.4" }
  }
}
