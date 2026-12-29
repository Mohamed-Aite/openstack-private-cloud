# Private Cloud with OpenStack

Mohamed Ait Ezzaouite - Master SITBD, FST Tanger

Project for the Cloud and Edge Computing course (Prof. C. El Amrani). I built a small private cloud on my own PC, in three parts:

1. **Deploy**: OpenStack with DevStack, a CirrOS VM (IaaS) and a web app on an Ubuntu VM (SaaS)
2. **Automate**: a CentOS VM created with Terraform
3. **Monitor**: a Python script that checks the instances every 5 minutes against a 99.5% availability SLA

## Architecture

```mermaid
flowchart LR
    PC[Windows PC<br/>browser, PuTTY] -->|route via 192.168.56.101| R
    subgraph VB[VirtualBox VM: Ubuntu + DevStack]
        R[router1<br/>public 172.24.4.0/24]
        R --> C[My-First-VM<br/>CirrOS, 10.0.0.53]
        R --> S[SaaS-Ubuntu<br/>TaskFlow, 10.0.0.60]
        R --> T[CentOS-Terraform<br/>10.0.0.47]
        TF[Terraform] -->|creates| T
        CR[Cron, every 5 min] --> M[monitor.py]
        M -->|Nova API| API[OpenStack API]
        M --> J[(sla.json)]
    end
```

The host VM has 11 GB of RAM and 3 CPUs.

## Repo content

| Path | Description |
|---|---|
| `devstack/local.conf.example` | DevStack configuration (Cinder and Swift disabled to save resources) |
| `terraform/main.tf` | CentOS instance |
| `monitoring/monitor.py` | Availability check |
| `monitoring/sla.json` | SLA file, in its initial state |
| `monitoring/crontab.example` | Cron rule |

## Part 1 - OpenStack

### Installation

On the Ubuntu VM, with a dedicated `stack` user that has sudo rights and `/opt/stack` as its home:

```bash
git clone https://opendev.org/openstack/devstack
cd devstack
# copy devstack/local.conf.example from this repo here as local.conf,
# then set the password and HOST_IP
./stack.sh
```

Horizon is then available at `http://<HOST_IP>/dashboard`. To use the command line, load the credentials first with `source openrc admin admin`.

### Network and IaaS

Neutron connects the private network (10.0.0.0/26) to the public one (172.24.4.0/24) through a router:

![Network topology in Horizon](docs/images/network-topology.png)

I created a key pair, opened ICMP and SSH in the security group, launched a CirrOS instance and connected to it with PuTTY through its floating IP:

![CirrOS instance](docs/images/cirros-instance.png)

![SSH session on the CirrOS VM](docs/images/cirros-ssh.png)

To reach the floating IPs from Windows, a route is needed. It has to be added again after each reboot:

```
route add 172.24.4.0 MASK 255.255.255.0 192.168.56.101
```

### SaaS: TaskFlow

TaskFlow is a multi-user task manager (Flask, SQLite, Bootstrap) that runs on an Ubuntu 20.04 instance. Users sign up, create tasks with a priority, and follow their status. Port 8080 is open in the security group, so it can be reached from the browser of the PC:

![TaskFlow home page](docs/images/taskflow-home.png)

![Task dashboard](docs/images/taskflow-tasks.png)

## Part 2 - Terraform

`main.tf` describes the CentOS VM. It needs a `CentOS` image in Glance and the `vbox-key` key pair.

```bash
source ~/devstack/openrc admin admin
cd terraform
terraform init
terraform apply
```

![terraform apply](docs/images/terraform-apply.png)

The instance was created in 21 seconds and shows up in Horizon:

![CentOS instance in Horizon](docs/images/centos-horizon.png)

## Part 3 - SLA monitoring

Every 5 minutes, `monitor.py` asks Nova for the state of the instances, updates the counters in `sla.json`, and compares the availability with the 99.5% target.

```bash
pip install openstacksdk
cp monitoring/monitor.py monitoring/sla.json /opt/stack/
crontab -e    # add the line from monitoring/crontab.example
```

To test it, I stopped the instance. The next check failed and the SLA was marked as not respected:

![sla.json after the outage](docs/images/sla-outage.png)

## Limitations

- A check succeeds as soon as one instance is active, so an outage of a single VM is not seen while another one is running.
- The counters are never reset, so the rate covers the whole period since the start and not each day.
- If the OpenStack API doesn't answer, the script stops with an error and the check isn't counted.
- DevStack is made for testing, not for production.
