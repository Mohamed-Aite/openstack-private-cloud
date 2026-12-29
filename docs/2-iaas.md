# 2. IaaS: a CirrOS instance

Previous: [Installation](1-installation.md) | [Back to the README](../README.md) | Next: [SaaS](3-saas.md)

With IaaS, the cloud provides a machine, a network and an IP. The user manages everything from the operating system up.

## Network

Neutron simulates the cables, switches and routers. `router1` connects the private network, where the instances are, to the public one.

![Network topology](images/network-topology.png)

| Network | Range | Use |
|---|---|---|
| private | 10.0.0.0/26 | Between instances |
| public | 172.24.4.0/24 | Floating IPs, to reach an instance from outside |

## SSH key

I created the `vbox-key` key pair. OpenStack puts the public key in the instance, and the private key stays on my PC.

![Key pair](images/key-pair.png)

## Security group

A security group is a virtual firewall around the instances. By default, incoming traffic from outside is blocked. I opened ICMP for ping and TCP 22 for SSH. Port 80 is also open.

![Security group rules](images/security-group-iaas.png)

## Instance

![CirrOS instance](images/cirros-instance.png)

I stopped it (Shutoff) and started it again (Active) from Horizon to test Nova.

## Connection with PuTTY

Windows doesn't know the 172.24.4.0/24 network, which only exists inside the VM. A route sends this traffic to the VM. It has to be added again after each reboot, in an administrator terminal:

```
route add 172.24.4.0 MASK 255.255.255.0 192.168.56.101
```

![PuTTY configuration](images/putty-config.png)

The login uses the key, without a password. The ping to 8.8.8.8 shows that the instance reaches the internet:

![SSH session](images/cirros-ssh.png)
