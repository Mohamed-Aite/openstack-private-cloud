# 5. SLA monitoring

Previous: [Terraform](4-terraform.md) | [Back to the README](../README.md) | Next: [Security](security.md)

An SLA (Service Level Agreement) is a contract between a cloud provider and its user. Here, the target is 99.5% availability.

## What 99.5% means

Over one day, 99.5% allows 7.2 minutes of downtime. With a check every 5 minutes, there are 288 checks a day:

| Failed checks in a day | Availability | SLA |
|---|---|---|
| 0 | 100% | respected |
| 1 | 99.65% | respected |
| 2 | 99.31% | not respected |

## SLA file

[`sla.json`](../monitoring/sla.json) holds both the contract and the measurements:

![Initial SLA file](images/sla-initial.png)

| Field | Meaning |
|---|---|
| `objectif_disponibilite` | Target, in % |
| `verifications_totales` | Number of checks |
| `verifications_reussies` | Number of successful checks |
| `disponibilite_actuelle` | Successful checks / total checks x 100 |
| `sla_respecte` | `true` if the availability reaches the target |
| `derniere_mise_a_jour` | Time of the last check |

## Script

[`monitor.py`](../monitoring/monitor.py) uses `openstacksdk`:

```mermaid
flowchart LR
    A["Connect<br/>(Keystone)"] --> B["Read sla.json"] --> C["List instances<br/>(Nova)"] --> D{"One is ACTIVE?"}
    D -->|yes| E["total + 1<br/>success + 1"]
    D -->|no| F["total + 1"]
    E --> G["Compute the rate,<br/>compare with 99.5%"]
    F --> G --> H["Write sla.json"]
```

![monitor.py](images/monitor-script.png)

## Cron

```
*/5 * * * * . /opt/stack/devstack/openrc admin admin && /usr/bin/python3 /opt/stack/monitor.py
```

- `*/5 * * * *`: every 5 minutes.
- `. openrc admin admin`: Cron starts with an almost empty environment, so the OpenStack credentials have to be loaded each time. The dot is the POSIX version of `source`.
- `&&`: the script only runs if the credentials were loaded.
- Full paths, because Cron doesn't start in the project folder.

![Crontab](images/crontab.png)

## Outage test

I stopped the instance and let the script run. The check failed and the SLA was marked as not respected:

![SLA file after the outage](images/sla-outage.png)

The rate is 0% because it was the first check since the counters were initialized.

## Limitations

- A check succeeds as soon as one instance is active, so an outage of a single VM is not seen while another one is running.
- The counters are never reset, so the rate covers the whole period since the start and not each day.
- If the OpenStack API doesn't answer, the script stops with an error and the check isn't counted.
- `ACTIVE` means that the VM is running for Nova. It doesn't prove that the application inside answers.
- No alert is sent when the SLA is not respected.
