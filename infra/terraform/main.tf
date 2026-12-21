terraform {
  required_version = ">= 1.5"

  required_providers {
    libvirt = {
      source  = "dmacvicar/libvirt"
      version = "~> 0.8.3" # el esquema cambió en la 0.9.x; fija la versión
    }
  }
}

provider "libvirt" {
  uri = var.libvirt_uri
}

# Imagen base (cloud image de Ubuntu) copiada al pool
resource "libvirt_volume" "base" {
  name   = var.base_volume_name
  pool   = var.pool_name
  source = var.base_image_path
  format = "qcow2"
}

# Disco de la VM: clon de la base, ampliado a 40 GB
resource "libvirt_volume" "disk" {
  name           = "${var.vm_name}.qcow2"
  pool           = var.pool_name
  base_volume_id = libvirt_volume.base.id
  size           = var.disk_gb * 1024 * 1024 * 1024
  format         = "qcow2"
}

# cloud-init: usuario, llave SSH y unión al clúster k3s como agente
resource "libvirt_cloudinit_disk" "init" {
  name = "${var.vm_name}-init.iso"
  pool = var.pool_name

  user_data = templatefile("${path.module}/cloud_init.yaml.tftpl", {
    hostname       = var.vm_name
    vm_user        = var.vm_user
    ssh_public_key = var.ssh_public_key
  })
}

resource "libvirt_domain" "vm" {
  name   = var.vm_name
  memory = var.memory_mb # MiB
  vcpu   = var.vcpus

  cpu {
    mode = "host-passthrough"
  }

  cloudinit = libvirt_cloudinit_disk.init.id

  network_interface {
    network_name   = var.network_name
    wait_for_lease = true
  }

  disk {
    volume_id = libvirt_volume.disk.id
  }

  console {
    type        = "pty"
    target_port = "0"
    target_type = "serial"
  }

  graphics {
    type        = "spice"
    listen_type = "address"
    autoport    = true
  }
}

output "ip" {
  value = libvirt_domain.vm.network_interface[0].addresses
}

output "ssh" {
  value = "ssh ${var.vm_user}@${libvirt_domain.vm.network_interface[0].addresses[0]}"
}