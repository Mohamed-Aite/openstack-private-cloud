# 3. SaaS: TaskFlow

Previous: [IaaS](2-iaas.md) | [Back to the README](../README.md) | Next: [Terraform](4-terraform.md)

With SaaS, the user only sees the application. They don't need the SSH key and don't know how much RAM the server has.

| | IaaS (CirrOS) | SaaS (TaskFlow) |
|---|---|---|
| What the user gets | A virtual machine | An application |
| How they access it | SSH with a key | Browser with an account |
| Who manages the system | The user | The provider |

## Instance

![SaaS instance, paused when the screenshot was taken](images/saas-instance.png)

TaskFlow listens on port 8080, so I opened it in the security group:

![Security group rules](images/security-group-saas.png)

![SSH connection to the instance](images/saas-ssh.png)

## Application

TaskFlow is a multi-user task manager written in Python.

| Component | Role |
|---|---|
| Flask 2.3.3 | Web framework |
| Werkzeug 2.3.7 | Password hashing |
| SQLite | Database |
| Bootstrap 5 | Interface |
| Gunicorn 21.2.0 | Production server, not used for this test |

![Starting TaskFlow](images/taskflow-start.png)

It is then available at `http://172.24.4.22:8080`:

![Home page](images/taskflow-home.png)

| Sign up | Log in |
|---|---|
| ![Sign up](images/taskflow-signup.png) | ![Log in](images/taskflow-login.png) |

Each user has their own dashboard. Tasks have a title, a description, a priority (low, medium, high) and a status (pending, in progress, done).

![Empty dashboard](images/taskflow-empty.png)

![New task](images/taskflow-new-task.png)

![Dashboard with a finished task](images/taskflow-dashboard.png)
