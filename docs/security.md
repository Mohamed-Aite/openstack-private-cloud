# Security

Previous: [SLA monitoring](5-monitoring.md) | [Back to the README](../README.md)

This page lists the security controls used in the project, the risks that remain, and how I would reduce them in production.

## Who secures what

In a public cloud, security is shared between the provider and the customer. In this private cloud I have both roles, so I have to cover every layer:

| Layer | IaaS (CirrOS, CentOS) | SaaS (TaskFlow) |
|---|---|---|
| Application, accounts | user | provider |
| Operating system, updates | user | provider |
| Security group rules | user | provider |
| Virtual network, hypervisor | provider | provider |
| Physical machine | provider | provider |

In SaaS, the user is still responsible for their password.

## Controls in place

Several layers protect an instance, so one mistake is not enough to expose everything (defense in depth):

```mermaid
flowchart LR
    U["Outside"] --> F["Floating IP<br/>only if assigned"] --> SG["Security group<br/>open ports only"] --> K["SSH key or<br/>app password"] --> VM["Instance"]
```

| Control | Where | What it protects against |
|---|---|---|
| Private network | Neutron | An instance without a floating IP, like CentOS-Terraform, can't be reached directly from outside |
| Security groups | Neutron | Incoming traffic from outside is blocked unless a rule allows it |
| SSH key pair | Nova | No password to guess or steal for SSH |
| Token authentication | Keystone | Every API call needs a valid identity |
| Dedicated `stack` user | Ubuntu | OpenStack is not installed as root |
| No secrets in the code | Terraform, Python | Credentials come from environment variables |
| Password hashing | TaskFlow | A stolen database doesn't directly give the passwords |
| `.gitignore` | This repo | SSH keys, Terraform state and `local.conf` can't be added by mistake |

### Security group rules

| Direction | Protocol | Port | Source | Reason |
|---|---|---|---|---|
| Ingress | ICMP | any | 0.0.0.0/0 | Ping |
| Ingress | TCP | 22 | 0.0.0.0/0 | SSH |
| Ingress | TCP | 80 | 0.0.0.0/0 | HTTP, not used by TaskFlow |
| Ingress | TCP | 5000 | 0.0.0.0/0 | Default Flask port, not used by TaskFlow |
| Ingress | TCP | 8080 | 0.0.0.0/0 | TaskFlow |
| Ingress | any | any | same group | Between instances |
| Egress | any | any | 0.0.0.0/0 | Outgoing traffic |

![Security group rules in Horizon](images/security-group-saas.png)

## Remaining risks

These are acceptable for a lab on a local network, but not for production.

| Risk | Affects | Consequence | Fix |
|---|---|---|---|
| Horizon and TaskFlow use HTTP | Confidentiality | Passwords travel in clear text | HTTPS with a reverse proxy |
| SSH open to 0.0.0.0/0 | Confidentiality | Any machine that reaches the network can try to log in | Allow only the admin's IP |
| One security group for all instances | Integrity | A port opened for TaskFlow is also open on the other VMs, and a compromised VM can reach the others on any port | One group per role |
| Ports 80 and 5000 open but not used | Integrity | Larger attack surface | Remove the rules |
| Terraform and Cron use the `admin` account | All | A leak gives full control of the cloud | Application credential with limited rights |
| Same password for all OpenStack services | All | One leak opens everything | One password per service, in a secrets manager |
| `terraform.tfstate` stored in clear text | Confidentiality | It can contain sensitive data | Encrypted remote backend with restricted access |
| CentOS 7, Ubuntu 20.04 and Python 3.8 | All | CentOS 7 and Python 3.8 no longer get security fixes, and the standard support of Ubuntu 20.04 has ended | Supported versions |
| TaskFlow runs on Flask's development server | Availability | Not designed for load or attacks | Gunicorn behind Nginx |
| Everything on one machine | Availability | One failure stops the whole cloud | Several nodes |

## Hardening examples

**These were not applied in the project.** They show how the main risks could be fixed.

A dedicated security group for TaskFlow, in Terraform, with SSH limited to one address:

```hcl
resource "openstack_networking_secgroup_v2" "web" {
  name        = "taskflow-web"
  description = "TaskFlow: HTTPS for everyone, SSH for the admin only"
}

resource "openstack_networking_secgroup_rule_v2" "https" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 443
  port_range_max    = 443
  remote_ip_prefix  = "0.0.0.0/0"
  security_group_id = openstack_networking_secgroup_v2.web.id
}

resource "openstack_networking_secgroup_rule_v2" "ssh_admin" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  remote_ip_prefix  = "192.168.56.1/32"
  security_group_id = openstack_networking_secgroup_v2.web.id
}
```

A read-only credential for the monitoring script, instead of the `admin` password. It is created once per project:

```bash
openstack application credential create sla-monitor --role reader
```

It only allows reading, and it can be revoked without changing any password (least privilege). The drawback is that it is limited to one project, while `all_projects=True` needs admin rights with Nova's default rules. The script would have to run once per project.

## Availability is part of security

Security covers confidentiality, integrity and availability. The [SLA monitoring](5-monitoring.md) covers the third one: it detects an outage and keeps a record of it. In a SOC, this kind of check would feed a SIEM and raise an alert.
