variable "libvirt_uri" {
  type    = string
  default = "qemu:///system"
}

variable "pool_name" {
  description = "Pool de libvirt (tipo dir) que apunta a /mnt/datos/libvirt/images"
  type        = string
  default     = "datos-pool"
}

variable "base_image_path" {
  description = "Ruta local a la cloud image de Ubuntu (.img)"
  type        = string
  default     = "/mnt/datos/libvirt/iso/ubuntu-26.04-server-cloudimg-amd64.img"
}

variable "vm_name" {
  type    = string
  default = "site-monitor"
}

variable "vm_user" {
  type    = string
  default = "alex"
}

variable "memory_mb" {
  type    = number
  default = 4096
}

variable "vcpus" {
  type    = number
  default = 2
}

variable "disk_gb" {
  type    = number
  default = 25
}

variable "network_name" {
  type    = string
  default = "default"
}

variable "ssh_public_key" {
  description = "Contenido de tu llave pública (~/.ssh/id_ed25519.pub)"
  type        = string
}

variable "base_volume_name" {
  type    = string
  default = "ubuntu-26.04-base-site-monitor.qcow2"
}
