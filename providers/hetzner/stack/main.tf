# The provider takes its project API token from HCLOUD_TOKEN.
data "hcloud_server_type" "this" {
  count = var.acknowledge_billable_resources ? 1 : 0
  name  = var.server_type
}

resource "terraform_data" "billing" {
  lifecycle {
    precondition {
      condition     = var.acknowledge_billable_resources
      error_message = "Hetzner servers are billable. Set acknowledge_billable_resources = true to provision this stack."
    }
  }
}

module "bootstrap" {
  source = "../../../shared/modules/docker-bootstrap"

  ssh_authorized_keys    = var.ssh_public_keys
  max_encoded_size_bytes = 32768
}

resource "hcloud_firewall" "this" {
  name = "${var.name_prefix}-ssh"

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "22"
    source_ips = var.ssh_source_cidrs
  }

  depends_on = [terraform_data.billing]
}

resource "hcloud_server" "main" {
  name         = "${var.name_prefix}-main"
  location     = var.location
  server_type  = var.server_type
  image        = "ubuntu-24.04"
  user_data    = "${module.bootstrap.user_data}\n${yamlencode(local.login)}"
  firewall_ids = [tonumber(hcloud_firewall.this.id)]
  labels       = { managed-by = "hitchlaunch" }

  public_net {
    ipv4_enabled = true
    ipv6_enabled = true
  }

  lifecycle {
    ignore_changes = [user_data]
  }
}

locals {
  login = {
    system_info = {
      default_user = {
        name        = "ubuntu"
        groups      = ["adm", "sudo"]
        sudo        = ["ALL=(ALL) NOPASSWD:ALL"]
        shell       = "/bin/bash"
        lock_passwd = true
      }
    }
    users = ["default"]
  }
}
