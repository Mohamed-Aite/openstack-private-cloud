# Private Cloud with OpenStack

A private cloud built from scratch on a single PC: deployed with OpenStack, automated with Terraform, and monitored against a 99.5% availability SLA.

Mohamed Ait Ezzaouite - Master SITBD, FST Tanger
Project for the Cloud and Edge Computing course (Prof. C. El Amrani)

![Network topology in Horizon](docs/images/network-topology.png)

## Overview

| Part | What I did | Tools |
|---|---|---|
| 1. Deploy | Installed OpenStack, then ran a CirrOS VM (IaaS) and a web app on an Ubuntu VM (SaaS) | DevStack, Keystone, Nova, Neutron, Glance, Horizon |
| 2. Automate | Created a CentOS VM from code | Terraform |
| 3. Monitor | Checked the instances every 5 minutes and measured the availability against an SLA | Python, openstacksdk, Cron |

Security runs through the three parts: SSH keys, security groups, network isolation and identity management. It has [its own page](docs/security.md), with what is in place and what is missing for production.

## Architecture

```mermaid
flowchart LR
    PC["Windows PC<br/>browser, PuTTY"] -->|"route via 192.168.56.101"| R
    subgraph VB["VirtualBox VM: Ubuntu + DevStack"]
        R["router1<br/>public 172.24.4.0/24"]
        subgraph NET["private network 10.0.0.0/26"]
            C["My-First-VM<br/>CirrOS, 10.0.0.53"]
            S["SaaS-Ubuntu<br/>TaskFlow, 10.0.0.60"]
            T["CentOS-Terraform<br/>10.0.0.47"]
        end
        R --> C
        R --> S
        R --- T
        TF["Terraform"] -->|"creates"| T
        CR["Cron, every 5 min"] --> M["monitor.py"]
        M -->|"reads instance states"| API["Nova API"]
        M -->|"updates"| J[("sla.json")]
    end
```

| Instance | Project | Image | Private IP | Floating IP | Created with |
|---|---|---|---|---|---|
| My-First-VM | demo | CirrOS 0.6.3 | 10.0.0.53 | 172.24.4.254 | Horizon |
| SaaS-Ubuntu | demo | Ubuntu 20.04 | 10.0.0.60 | 172.24.4.22 | Horizon |
| CentOS-Terraform | admin | CentOS 7 | 10.0.0.47 | none | Terraform |

### OpenStack services used

| Service | Role | In this project |
|---|---|---|
| Keystone | Identity | Authenticates users, Terraform and the monitoring script |
| Nova | Compute | Runs the instances and gives their state |
| Neutron | Network | Private network, router, floating IPs, security groups |
| Glance | Images | CirrOS, Ubuntu and CentOS images |
| Horizon | Dashboard | Web interface |

Cinder (volumes) and Swift (object storage) are disabled to save resources.

## Documentation

| Guide | Content |
|---|---|
| [1. Installation](docs/1-installation.md) | VirtualBox VM, `stack` user, DevStack, system and cloud identities |
| [2. IaaS](docs/2-iaas.md) | Network, SSH key, security group, CirrOS instance, PuTTY |
| [3. SaaS](docs/3-saas.md) | TaskFlow on an Ubuntu instance |
| [4. Terraform](docs/4-terraform.md) | CentOS instance as code |
| [5. SLA monitoring](docs/5-monitoring.md) | Availability script, Cron, outage test |
| [Security](docs/security.md) | Controls in place, risks, hardening |

## Results

- **IaaS**: CirrOS instance reachable over SSH with a key, with internet access
- **SaaS**: TaskFlow reachable from the browser of the host PC
- **IaC**: CentOS instance created by `terraform apply` in 21 seconds
- **SLA**: an outage was simulated by stopping an instance, and the first version of the script marked the SLA as not respected

| TaskFlow | Terraform |
|---|---|
| ![TaskFlow home page](docs/images/taskflow-home.png) | ![terraform apply](docs/images/terraform-apply.png) |

## Repo content

```
├── devstack/local.conf.example   # DevStack configuration
├── terraform/main.tf             # CentOS instance
├── monitoring/
│   ├── monitor.py                # Availability per instance and per day
│   ├── test_monitor.py           # Tests with a simulated API
│   ├── sla.json                  # SLA target
│   ├── requirements.txt          # Python dependencies
│   └── crontab.example           # Cron rule
└── docs/                         # Guides and screenshots
```

The source code of TaskFlow is not in this repo yet.

## Quick start

You need an Ubuntu VM. Mine had 11 GB of RAM, 3 CPUs and a 100 GB disk.

```bash
# 1. OpenStack, as the stack user
git clone https://opendev.org/openstack/devstack && cd devstack
#    copy devstack/local.conf.example from this repo here as local.conf and edit it
./stack.sh

# 2. Terraform: needs a "CentOS" image and a "vbox-key" key pair in OpenStack
source /opt/stack/devstack/openrc admin admin
cd <this repo>/terraform
terraform init && terraform apply

# 3. Monitoring
pip install -r ../monitoring/requirements.txt
cp ../monitoring/monitor.py ../monitoring/sla.json /opt/stack/
crontab -e    # add the line from monitoring/crontab.example
```

## Limitations

- DevStack is made for testing. Everything runs on one machine, so if it stops, the whole cloud stops.
- The monitoring script has known limits, listed in [its guide](docs/5-monitoring.md#limitations).
- Traffic to Horizon and TaskFlow is not encrypted. See [Security](docs/security.md).
