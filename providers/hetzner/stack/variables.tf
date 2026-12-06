variable "name_prefix" {
  description = "Prefix for the Hetzner server and firewall."
  type        = string
  default     = "hitchlaunch"
}

variable "location" {
  description = "Hetzner location for the VM."
  type        = string
}

variable "server_type" {
  description = "Hetzner server type, used to look up the VM's architecture."
  type        = string
}

variable "ssh_public_keys" {
  description = "Public keys cloud-init installs for the ubuntu user."
  type        = list(string)

  validation {
    condition     = length(var.ssh_public_keys) > 0
    error_message = "Give at least one SSH public key."
  }
}

variable "ssh_source_cidrs" {
  description = "IPv4 or IPv6 networks allowed to connect over SSH."
  type        = list(string)

  validation {
    condition     = length(var.ssh_source_cidrs) > 0 && alltrue([for cidr in var.ssh_source_cidrs : can(cidrhost(cidr, 0))])
    error_message = "Give at least one valid SSH source CIDR."
  }
}

variable "acknowledge_billable_resources" {
  description = "Permit the server and its primary IPs to incur charges."
  type        = bool
  default     = false
}
