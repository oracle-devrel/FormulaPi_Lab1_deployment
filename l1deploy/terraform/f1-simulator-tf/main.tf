module "db_admin_password" {
  source   = "./modules/password"
  password = var.ADMIN_PASSWORD
}

module "db" {
  count = var.create_database ? 1 : 0

  source = "./modules/autonomous_db"
  depends_on = [
    module.db_admin_password,
  ]

  is_free_tier             = var.IS_FREE_TIER
  db_workload              = var.autonomous_database_type
  cpu_core_count           = var.autonomous_database_cpu_core_count
  compute_model            = var.autonomous_database_compute_model
  compute_count            = var.autonomous_database_compute_count
  data_storage_size_in_tbs = var.autonomous_database_data_storage_size_in_tbs
  data_storage_size_in_gb  = var.autonomous_database_data_storage_size_in_gb
  admin_password           = module.db_admin_password.content
  compartment_id           = var.compartment_ocid
  display_name             = var.ADB_NAME
  freeform_tags            = var.freeform_tags["db"]
  customer_contacts        = var.customer_contacts
  db_version               = var.db_version
}

module "wallet" {
  source = "./modules/wallet"
  depends_on = [
    module.db,
    module.db_admin_password
  ]

  db_id              = var.create_database ? module.db[0]._id : var.database
  wallet_password    = module.db_admin_password.content
  wallet_install_dir = var.INSTALL_HOME
}

module "db_user_password" {
  source   = "./modules/password"
  password = var.DB_PASSWORD
}

module "database_configuration" {
  source = "./modules/configuration"

  depends_on = [
    module.db_admin_password,
    module.db_user_password,
    module.wallet,
  ]

  environment = {
    ASSET_DIR      = "${path.module}/assets/cloud",
    INSTALL_HOME   = var.INSTALL_HOME,
    WALLET_DIR     = var.INSTALL_HOME,
    ADB_NAME       = var.create_database ? var.ADB_NAME : data.oci_database_autonomous_database.provisioned_autonomous_database.db_name,
    DB_USER        = upper(var.DB_USER),
    DB_PASSWORD    = module.db_user_password.content,
    DB_SCHEMA      = upper(var.DB_SCHEMA),
    APEX_WORKSPACE = upper(var.APEX_WORKSPACE),
    ADMIN_PASSWORD = module.db_admin_password.content,
  }

  create_command = "bash ./scripts/run_configuration.sh"
}

data "oci_database_autonomous_database" "provisioned_autonomous_database" {
  autonomous_database_id = var.create_database ? module.db[0]._id : var.database
}

module "f1sim_vcn" {
  source  = "oracle-terraform-modules/vcn/oci"
  version = "3.6.0"

  # general oci parameters
  compartment_id = var.compartment_ocid
  vcn_name       = "f1sim_vcn"

  # vcn parameters
  lockdown_default_seclist = true # boolean: true or false
  create_internet_gateway  = true
  create_service_gateway   = false
  subnets = {
    f1sim_public_vcn = {
      name       = "f1sim_public_subnet"
      type       = "public"
      cidr_block = "10.0.0.0/24"
    }
  }
}


resource "oci_core_network_security_group" "data_ingestion_nsg" {
  #Required
  compartment_id = var.compartment_ocid
  vcn_id         = module.f1sim_vcn.vcn_id
  display_name   = "data_ingestion_nsg"
}

resource "oci_core_network_security_group_security_rule" "data_ingestion_nsg_rule" {
  #Required
  network_security_group_id = oci_core_network_security_group.data_ingestion_nsg.id
  direction                 = "INGRESS"
  protocol                  = "17"
  # destination = "0.0.0.0/0"
  source      = var.local_cidr_block // "0.0.0.0/0"
  source_type = "CIDR_BLOCK"
  udp_options {
    destination_port_range {
      #Required
      min = 20777
      max = 20777
    }
  }
}


# * This module will create a shape-based Compute Instance. OCPU and memory values are defined by the provided value for shape.
module "f1sim_instance" {
  source  = "oracle-terraform-modules/compute-instance/oci"
  version = "2.4.1"
  # general oci parameters
  compartment_ocid = var.compartment_ocid
  # compute instance parameters
  ad_number                   = var.instance_ad_number
  instance_count              = var.instance_count
  instance_display_name       = var.instance_display_name
  instance_state              = var.instance_state
  instance_flex_memory_in_gbs = var.instance_flex_memory_in_gbs # only used if shape is Flex type
  instance_flex_ocpus         = var.instance_flex_ocpus
  shape                       = var.shape
  source_ocid                 = var.source_ocid
  source_type                 = var.source_type
  cloud_agent_plugins         = var.cloud_agent_plugins
  # operating system parameters
  ssh_public_keys = "${var.ssh_public_keys}\n${tls_private_key.public_private_key_pair.public_key_openssh}"
  user_data       = base64encode("#cloud-config\nruncmd:\n  - echo Provisioned-by-Terraform >> /etc/motd\n")
  # networking parameters
  assign_public_ip     = true
  public_ip            = "EPHEMERAL" # NONE, RESERVED or EPHEMERAL
  subnet_ocids         = [module.f1sim_vcn.subnet_id["f1sim_public_subnet"]]
  primary_vnic_nsg_ids = [oci_core_network_security_group.data_ingestion_nsg.id]
  # storage parameters
  boot_volume_backup_policy = var.boot_volume_backup_policy
}



resource "tls_private_key" "public_private_key_pair" {
  algorithm = "RSA"
  rsa_bits  = 3072
}

resource "local_sensitive_file" "ssh_key_private" {
  file_permission = "0600"
  content         = tls_private_key.public_private_key_pair.private_key_pem
  filename        = "${path.module}/id_rsa"

}

resource "null_resource" "export_file_wallet" {
  depends_on = [
    module.wallet,
    module.f1sim_instance,
    oci_core_network_security_group_security_rule.ssh,
    oci_core_network_security_group_security_rule.egress,
  ]

  connection {
    agent       = false
    timeout     = "30m"
    host        = module.f1sim_instance.public_ip_all_attributes[0]["ip_address"]
    user        = "opc"
    private_key = tls_private_key.public_private_key_pair.private_key_pem
  }

  provisioner "remote-exec" {
    inline = [
      "sudo cloud-init status --wait",
      "sudo dnf install -y python3.11 python3.11-pip",
      "sudo dnf install -y git",
      "sudo firewall-cmd --permanent --zone=public --add-port=20777/udp",
      "sudo firewall-cmd --reload",

    ]
  }

  provisioner "file" {
    source      = "${path.module}/assets/ingestion.tar.gz"
    destination = "/home/opc/ingestion.tar.gz"
  }

  provisioner "remote-exec" {
    inline = [
      "mkdir -p /home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts",
      "tar xzf /home/opc/ingestion.tar.gz -C /home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts",
      "chmod +x /home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts/bin/*.sh",
      "printf '\nexport F1SIM_HOME=/home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts\n' >> /home/opc/.bashrc"
    ]
  }

  provisioner "file" {
    source      = "${var.INSTALL_HOME}/wallet.zip"
    destination = "/home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts/Wallet.zip"
  }

}

# The default security list is locked down; all access is explicit in this NSG.
resource "oci_core_network_security_group_security_rule" "ssh" {
  network_security_group_id = oci_core_network_security_group.data_ingestion_nsg.id
  direction                 = "INGRESS"
  protocol                  = "6"
  source                    = var.ssh_cidr_block
  source_type               = "CIDR_BLOCK"
  tcp_options {
    destination_port_range {
      min = 22
      max = 22
    }
  }
}
resource "oci_core_network_security_group_security_rule" "egress" {
  network_security_group_id = oci_core_network_security_group.data_ingestion_nsg.id
  direction                 = "EGRESS"
  protocol                  = "all"
  destination               = "0.0.0.0/0"
  destination_type          = "CIDR_BLOCK"
}
