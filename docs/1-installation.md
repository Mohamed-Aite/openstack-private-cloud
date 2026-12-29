# 1. Installation

[Back to the README](../README.md) | Next: [IaaS](2-iaas.md)

## The host VM

Everything runs in one Ubuntu VM on VirtualBox. OpenStack starts many services, so the VM needs resources: I gave it 11 GB of RAM, 3 CPUs and a 100 GB disk.

![VirtualBox VM](images/virtualbox-vm.png)

## The stack user

DevStack must not be installed as root. I created a `stack` user with sudo rights and `/opt/stack` as its home:

```bash
sudo useradd -s /bin/bash -d /opt/stack -m stack
echo "stack ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/stack
sudo chmod 755 /opt/stack
sudo -u stack -i
```

![stack user](images/stack-user.png)

![stack home folder](images/stack-home.png)

## DevStack

```bash
git clone https://opendev.org/openstack/devstack
cd devstack
```

![Official DevStack repo](images/devstack-remote.png)

![DevStack files](images/devstack-files.png)

The `local.conf` file gives DevStack the passwords and the host IP. I disabled Cinder and Swift, which this project doesn't need, to make the installation lighter. A template is in [`devstack/local.conf.example`](../devstack/local.conf.example).

![local.conf with the password hidden](images/local-conf.png)

`./stack.sh` then installs the packages, sets up the database, creates the default networks and starts the services. At the end, it prints the address of Horizon.

![Horizon login page](images/horizon-login.png)

## Two layers of identity

Being logged in on Ubuntu doesn't mean being logged in on the cloud.

| | System identity | Cloud identity |
|---|---|---|
| User | `stack` | `admin` or `demo` |
| Checked by | Ubuntu | Keystone |
| Gives access to | Files and programs of the VM | Instances, networks, images |

The `openrc` script loads the cloud identity in the terminal, as environment variables:

```bash
source openrc admin admin    # user, then project
openstack user list
```

![OpenStack users](images/openstack-users.png)

The list has people (`admin`, `demo`), service accounts (`nova`, `neutron`, `glance`, `placement`) and accounts linked to roles (`system_reader`, `demo_reader`...).
