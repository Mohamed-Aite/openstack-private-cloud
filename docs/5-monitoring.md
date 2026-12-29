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

## How it works

[`monitor.py`](../monitoring/monitor.py) uses `openstacksdk`. At each run, it checks every instance of every project:

```mermaid
flowchart LR
    A["Read sla.json"] --> B{"New day?"}
    B -->|yes| C["Archive the day,<br/>reset the counters"]
    B -->|no| D
    C --> D["List the instances<br/>(Keystone, Nova)"]
    D --> E["For each instance:<br/>total + 1,<br/>success + 1 if ACTIVE"]
    D -->|API error| F["Count an API error"]
    E --> G["Compute the rates,<br/>compare with 99.5%"]
    G --> H["Write sla.json"]
    F --> H
```

Some choices behind it:

- **All projects.** By default, Nova only lists the instances of the current project. `CentOS-Terraform` is in the `admin` project and the two other instances are in `demo`, so the script asks for `all_projects=True`. This needs admin rights.
- **One rate per instance.** The SLA is respected only if each instance reaches 99.5%. An average would hide the outage of one VM among several healthy ones.
- **Daily evaluation.** The counters restart every day and the previous day goes to `historique`.
- **A missing instance counts as down.** If an instance seen earlier in the day disappears, its status becomes `ABSENTE`. This also applies to an instance deleted on purpose, until the end of the day.
- **An API error is not a VM outage.** If OpenStack doesn't answer, the state of the instances is unknown. The error is counted separately, in `erreurs_api`.

## SLA file

[`sla.json`](../monitoring/sla.json) only holds the target at first. The script adds the report. Example with one paused instance out of three:

```json
{
    "objectif_disponibilite": 99.5,
    "date": "2026-04-10",
    "verifications_totales": 3,
    "verifications_reussies": 2,
    "disponibilite_actuelle": 66.67,
    "sla_respecte": false,
    "erreurs_api": 0,
    "derniere_mise_a_jour": "2026-04-10 10:00:00",
    "instances": {
        "<instance id>": {
            "verifications_totales": 1,
            "verifications_reussies": 0,
            "nom": "SaaS-Ubuntu",
            "statut": "PAUSED",
            "disponibilite": 0.0,
            "sla_respecte": false
        }
    },
    "historique": []
}
```

(Only one of the three instances is shown.)

## Installation

```bash
pip install -r monitoring/requirements.txt
cp monitoring/monitor.py monitoring/sla.json /opt/stack/
crontab -e    # add the line below
```

```
*/5 * * * * . /opt/stack/devstack/openrc admin admin && /usr/bin/python3 /opt/stack/monitor.py >> /opt/stack/monitor.log 2>&1
```

- `*/5 * * * *`: every 5 minutes.
- `. openrc admin admin`: Cron starts with an almost empty environment, so the OpenStack credentials have to be loaded each time. The dot is the POSIX version of `source`.
- `&&`: the script only runs if the credentials were loaded.
- `>> monitor.log 2>&1`: keeps the errors in a file.
- Full paths, because Cron doesn't start in the project folder.

## Tests

The tests use a simulated OpenStack API, so they run without a cloud:

```bash
cd monitoring
python3 -m unittest
```

They cover a partial outage, the 99.5% threshold over a full day, the change of day, a missing instance and an API error. This version has not been run on the real cloud yet.

## First version

The project was first tested with a simpler script, on the real cloud. A check succeeded as soon as one instance of the `admin` project was active, and the counters were never reset.

| Script | Crontab |
|---|---|
| ![First version of monitor.py](images/monitor-script.png) | ![Crontab](images/crontab.png) |

I stopped the instance and let the script run. The check failed and the SLA was marked as not respected:

| Before | After the outage |
|---|---|
| ![Initial SLA file](images/sla-initial.png) | ![SLA file after the outage](images/sla-outage.png) |

The current version fixes what this one missed: the instances of the other projects, the outage of a single VM, and the daily evaluation.

## Limitations

- `ACTIVE` means that the VM is running for Nova. It doesn't prove that the application inside answers.
- An outage shorter than 5 minutes can happen between two checks and not be seen.
- An instance stopped on purpose counts as an outage.
- No alert is sent when the SLA is not respected.
