mock_provider "hcloud" {
  mock_data "hcloud_server_type" {
    defaults = { architecture = "arm" }
  }

  mock_resource "hcloud_firewall" {
    defaults = { id = "123" }
  }
}

variables {
  location        = "fsn1"
  server_type     = "cax11"
  ssh_public_keys = ["ssh-ed25519 fixture"]
  ssh_source_cidrs = [
    "203.0.113.10/32",
  ]
}

run "requires_opt_in" {
  command         = plan
  expect_failures = [terraform_data.billing]
}

run "publishes_the_arm_host" {
  command = apply

  variables {
    acknowledge_billable_resources = true
  }

  assert {
    condition     = output.hosts[0].provider == "hetzner" && output.hosts[0].arch == "arm64" && output.hosts[0].ssh_user == "ubuntu"
    error_message = "The Hetzner host should use the shared inventory contract and the server's reported architecture."
  }
}
