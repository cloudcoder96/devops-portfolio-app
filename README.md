# DevOps Portfolio App

Hi, I'm Sulav. I built this little project while teaching myself DevOps, mostly to stop just watching tutorials and actually deploy something real.

It's a tiny Flask app — there's not much to it on purpose. I wanted the hard part to be everything around the app: Docker, AWS, Terraform, that stuff. I got it running on ECS Fargate behind a load balancer, checked it live, and then tore it all down so I wouldn't get billed for leaving it up.

Repo: https://github.com/cloudcoder96/devops-portfolio-app

## Where it's at

I ran it locally in Docker first, then deployed it to AWS. The `/health` endpoint came back with `{"status": "ok"}` from the actual load balancer address, which honestly was the best part — it worked outside my laptop.

After that I ran `terraform destroy` and removed everything. The ALB and Fargate would have cost around $25-30 a month just sitting there, and this was a learning project, so no point paying for it. The code is all here if I want to put it back up — it only takes a few minutes.

## What the app does

Like I said, not much:

- `/` is just the home route
- `/health` returns `{"status": "ok"}`
- `/metrics` is where Prometheus reads the numbers from — request counts, status codes, that kind of thing

That second one matters because the load balancer pings it to decide if the container is healthy. If it doesn't answer, traffic doesn't get sent there.

## What I used

Python and Flask for the app, Gunicorn to run it, and Docker to package it up. On the AWS side it's ECR for the image, ECS Fargate to run it, and an Application Load Balancer in front. I wrote all the AWS setup in Terraform instead of clicking around in the console — default VPC, a couple of security groups, an IAM execution role, and CloudWatch for logs.

GitHub Actions runs CI on every push — it builds the image, runs the container, and checks `/health` and the home page. For monitoring I run Prometheus and Grafana locally with Docker Compose, watching the app's `/metrics` endpoint.

## What's in here

```text
devops-portfolio-app/
├── app.py                  # the Flask app
├── requirements.txt        # Flask and Gunicorn
├── Dockerfile
├── docker-compose.yml      # app + Prometheus + Grafana together
├── prometheus.yml          # tells Prometheus where to scrape
├── .github/workflows/ci.yml
├── .gitignore              # keeps .terraform/, tfstate files, and secrets out of Git
└── terraform/
    ├── main.tf             # ECR repo and ECS cluster
    ├── ecs.tf              # ALB, ECS service/task, security groups, IAM role, logs
    └── .terraform.lock.hcl
```

## Run it locally

You just need Docker Desktop running.

```bash
docker build -t devops-portfolio-app .
docker run -d --name portfolio-app -p 5000:5000 devops-portfolio-app
```

Then check http://localhost:5000 and http://localhost:5000/health — the second one should give you the `{"status": "ok"}` response.

```bash
docker stop portfolio-app
docker start portfolio-app
```

Or run it with monitoring — app, Prometheus, and Grafana all at once:

```bash
docker compose up --build -d
```

Then the app is at http://localhost:5000, Prometheus at http://localhost:9090 (check the target shows UP), and Grafana at http://localhost:3000 (admin/admin for local use). In Grafana, add Prometheus as a data source with the URL `http://prometheus:9090` — inside Docker, containers find each other by service name, not localhost. That one took me a second to get. Same reason `prometheus.yml` scrapes `app:5000`.

Refresh the home page a few times and graph `flask_http_request_total` — you'll see the line jump. The little 404 line is just the browser asking for a favicon the app doesn't have.

```bash
docker compose down
```

## Put it on AWS

You'll need the AWS CLI set up and Terraform installed, plus an IAM user that can touch ECR, ECS, ELB, VPC, IAM, and CloudWatch Logs. I learned that part the hard way — I kept hitting AccessDenied errors and had to add policies one by one until the deploy went through.

First, create the ECR repo with Terraform (step below), then push the image. On Windows I had to do the ECR login in `cmd`, not PowerShell — the piping just wouldn't work for me in PowerShell.

```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

docker build -t devops-portfolio-app .
docker tag devops-portfolio-app:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/devops-portfolio-app:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/devops-portfolio-app:latest
```

Then build the rest:

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

That creates the load balancer, target group and listener, the Fargate service and task, the security groups, and the IAM role and log group.

Once the task is up, hit `http://<alb-dns-name>/health`. If you get a 503 at first, just wait a bit and refresh — it's still starting up.

## Taking it back down

Don't skip this part if you're just trying it out — the ALB charges you even when nothing is running on it.

```bash
cd terraform
terraform destroy
```

Two things that tripped me up when I did it:

Scaling the service down to 0 stops the task, but it doesn't stop the bill. Only the full destroy does that.

And if destroy fails because there are still images in ECR, you have to force-delete the repo first, then run it again:

```bash
aws ecr delete-repository --repository-name devops-portfolio-app --force --region us-east-1
terraform destroy
```

When it finishes cleanly you'll see `Destroy complete!`

## Stuff I actually learned from this

A Docker build only sees what's saved on disk. I learned this twice. Once I had an empty `requirements.txt` because I hadn't saved the file, so Gunicorn never got installed and I sat there confused about why the container wouldn't start. Check the file is saved before you rebuild — sounds obvious, wasn't to me at the time.

Little typos cost real time too. A space after the colon in `python: 3.12-slim` and missing dots on my `COPY` lines in the Dockerfile both broke the build in ways that weren't obvious from the error.

Reading the Terraform plan matters. Some changes update in place, some destroy and recreate the thing. I didn't get that until I changed something small and watched the plan show it being replaced.

And I finally get how the AWS pieces fit together — Fargate runs the container, the ALB is the front door, the target group and health check decide if it's ready for traffic. It made a lot more sense once I broke it and fixed it myself instead of just reading about it.

## What's next

CI and monitoring are done now. Next I want the CD half — pushing the image to ECR and running Terraform from GitHub Actions with a manual approval before anything touches AWS. After that, Kubernetes.

If you're learning DevOps too and any of this is useful, feel free to clone it and mess with it. That's kind of the point.
