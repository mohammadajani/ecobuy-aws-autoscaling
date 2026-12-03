# EcoBuy AWS Auto Scaling

Module 2 Compute Solution by [Mohammad Husain Ajani](https://github.com/mohammadajani).

EcoBuy is a stateless Python storefront deployed on EC2 across two Availability Zones. An Application Load Balancer routes requests to healthy instances. A target-tracking policy aims for 50% average EC2 CPU and scales the fleet between two and four instances.

## Repository contents

| File | Purpose |
|---|---|
| `app.py` | Python storefront and health endpoint |
| `ecobuy-stack.json` | AWS CloudFormation template for the T3 Standard baseline |
| `ecobuy-stack-unlimited.json` | CloudFormation template used for the T3 Unlimited experiment |
| `replay.py` | Bounded traffic replay and per-minute results collector |
| `datasets/traffic.csv` | Synthetic hourly traffic used by the replay |
| `datasets/synthetic_metrics.json` | Synthetic performance scenario for planning |

## Reproduce the lab

1. In AWS CloudFormation, choose **Asia Pacific (Sydney)** and upload the template for the experiment you want to run. Supply your test client's public IPv4 address with `/32` as `ClientCidr`. Acknowledge IAM resource creation.
2. Once the stack is complete, verify that the target group shows two healthy targets. Open the stack's **AppUrl** output from the configured test connection.
3. From the folder containing `replay.py`, run the command below with your own stack URL.

   ```powershell
   python .\replay.py "http://YOUR-ALB-DNS/" --peak-rps 80 --seconds-per-hour 60 --output observed-results.json
   ```

4. Observe the fleet in CloudWatch and **EC2 → Auto Scaling Groups → Activity**. The replay writes attempted requests, client errors, skipped request slots, successful-request latency and serving hosts. Save the evidence before deleting the lab stack.

The Standard run stayed at two instances. The Unlimited run triggered automatic scale-out to four. CloudFormation, EC2, load balancing and monitoring resources are deployed to the student's AWS lab account. The report and account-specific deployment evidence accompany the course submission.
