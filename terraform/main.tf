terraform {
  required_providers {
    openstack = {
      source  = "terraform-provider-openstack/openstack"
    }
  }
}

provider "openstack" {
  # This tells Terraform to use the environment variables
  # from the 'source ~/devstack/openrc' command you ran earlier.
}

resource "openstack_compute_instance_v2" "CentOS" {
  name            = "CentOS-Terraform"
  image_name      = "CentOS"      # Make sure this matches your 'openstack image list'
  flavor_name     = "m1.small"
  key_pair        = "vbox-key"
  security_groups = ["default"]

  network {
    name = "private"
  }
}
