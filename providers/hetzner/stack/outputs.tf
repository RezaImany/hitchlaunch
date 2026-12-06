output "hosts" {
  description = "The paid Hetzner VM in the HitchLaunch host contract."
  value = [{
    provider   = "hetzner"
    name       = "main"
    id         = tostring(hcloud_server.main.id)
    public_ip  = hcloud_server.main.ipv4_address
    private_ip = null
    ssh_user   = "ubuntu"
    arch       = try(data.hcloud_server_type.this[0].architecture == "arm" ? "arm64" : "amd64", "amd64")
    region     = var.location
    size       = hcloud_server.main.server_type
  }]
}
