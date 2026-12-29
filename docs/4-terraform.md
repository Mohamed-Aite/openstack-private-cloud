# 4. Terraform: a CentOS instance as code

Previous: [SaaS](3-saas.md) | [Back to the README](../README.md) | Next: [SLA monitoring](5-monitoring.md)

Creating a VM by hand means going through many screens, and nothing guarantees the same result the next time. With Infrastructure as Code, the VM is described in a file that can be reviewed, versioned and run again.

Terraform is declarative: the file describes the result, and Terraform works out the actions needed to get there.

## Configuration

[`terraform/main.tf`](../terraform/main.tf) has the OpenStack provider and one instance:

![main.tf](images/terraform-main.png)

There are no credentials in the file. The provider reads them from the environment variables set by `openrc`.

The `CentOS` image has to be in Glance first:

```bash
source /opt/stack/devstack/openrc admin admin
openstack image create "CentOS" --file CentOS-7-x86_64-GenericCloud.qcow2 --disk-format qcow2 --container-format bare --public
```

## Deployment

`terraform init` downloads the OpenStack provider:

![terraform init](images/terraform-init.png)

`terraform apply` shows the plan, asks for confirmation, then creates the instance:

![Plan](images/terraform-plan.png)

![Instance created in 21 seconds](images/terraform-apply.png)

## Check

The instance is visible from the command line and in Horizon:

![openstack server list](images/terraform-server-list.png)

![Horizon](images/centos-horizon.png)

`terraform destroy` removes it.
