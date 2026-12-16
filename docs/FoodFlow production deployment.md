# FoodFlow production deployment

This runbook deploys FoodFlow to one Ubuntu EC2 instance. The instance serves the built React application with Nginx and runs the Flask API with Gunicorn on `127.0.0.1:5000`. DynamoDB and SNS remain managed AWS services.

The runtime never receives an AWS access key. The EC2 instance profile supplies boto3 credentials through the instance metadata service. Use an operator AWS profile, AWS CloudShell, or an approved CI identity only for one-time provisioning and IAM setup.

## 1. Choose the AWS region and operator shell

Set these variables in a local shell or AWS CloudShell. The values are not application credentials.

```bash
export AWS_REGION=ap-south-1
export AWS_PROFILE=foodflow-admin
export AWS_ACCOUNT_ID="$(aws sts get-caller-identity --profile "$AWS_PROFILE" --query Account --output text)"
export VPC_ID="vpc-REPLACE_ME"
export SUBNET_ID="subnet-REPLACE_ME"
export KEY_NAME="foodflow-ec2-key"
```

The operator identity needs permission to create the EC2 instance, security group, IAM role/profile, DynamoDB tables, and SNS topic. Restrict this identity separately from the EC2 runtime role.

## 2. Create the IAM role and instance profile

The runtime policy in `aws/ec2-food-delivery-policy.json` contains explicit `<AWS_REGION>` and `<AWS_ACCOUNT_ID>` placeholders. Resolve those placeholders before creating the policy. Do not add `iam:*`, `dynamodb:CreateTable`, or `sns:Subscribe` to the runtime policy.

```bash
sed -e "s/<AWS_REGION>/$AWS_REGION/g" \
    -e "s/<AWS_ACCOUNT_ID>/$AWS_ACCOUNT_ID/g" \
    aws/ec2-food-delivery-policy.json > /tmp/foodflow-ec2-policy.json

aws iam create-policy \
  --profile "$AWS_PROFILE" \
  --policy-name FoodFlowEC2Runtime \
  --policy-document file:///tmp/foodflow-ec2-policy.json

aws iam create-role \
  --profile "$AWS_PROFILE" \
  --role-name FoodFlowEC2Role \
  --assume-role-policy-document file://deploy/ec2-trust-policy.json

export POLICY_ARN="arn:aws:iam::$AWS_ACCOUNT_ID:policy/FoodFlowEC2Runtime"
aws iam attach-role-policy \
  --profile "$AWS_PROFILE" \
  --role-name FoodFlowEC2Role \
  --policy-arn "$POLICY_ARN"

aws iam create-instance-profile \
  --profile "$AWS_PROFILE" \
  --instance-profile-name FoodFlowEC2Profile

aws iam add-role-to-instance-profile \
  --profile "$AWS_PROFILE" \
  --instance-profile-name FoodFlowEC2Profile \
  --role-name FoodFlowEC2Role
```

Wait for the profile association to propagate before launching the instance:

```bash
sleep 15
aws iam get-instance-profile \
  --profile "$AWS_PROFILE" \
  --instance-profile-name FoodFlowEC2Profile \
  --query 'InstanceProfile.Roles[0].RoleName' \
  --output text
```

## 3. Create a security group

The required inbound ports are SSH, HTTP, and HTTPS. Restrict SSH to the evaluator or operator public IP. Keep ports 5000 and 8000 closed to the internet; Gunicorn and the Vite development server are not public services in production.

```bash
export MY_IP="$(curl -4 -s https://checkip.amazonaws.com)/32"
export SG_ID="$(aws ec2 create-security-group \
  --profile "$AWS_PROFILE" \
  --group-name foodflow-web-sg \
  --description 'FoodFlow public web and restricted SSH' \
  --vpc-id "$VPC_ID" \
  --query GroupId --output text)"

aws ec2 authorize-security-group-ingress --profile "$AWS_PROFILE" --group-id "$SG_ID" \
  --ip-permissions \
  "IpProtocol=tcp,FromPort=22,ToPort=22,IpRanges=[{CidrIp=$MY_IP,Description='operator SSH'}]" \
  "IpProtocol=tcp,FromPort=80,ToPort=80,IpRanges=[{CidrIp=0.0.0.0/0,Description='public HTTP'}]" \
  "IpProtocol=tcp,FromPort=443,ToPort=443,IpRanges=[{CidrIp=0.0.0.0/0,Description='public HTTPS'}]"
```

For a team evaluation, add each teammate's current public IP as a separate port 22 rule. Remove temporary SSH rules after the demonstration.

## 4. Launch an Ubuntu EC2 instance

Use Ubuntu Server 24.04 LTS, an EBS-backed `t3.micro` for the default choice, or `t2.micro` when the region still offers it and the capstone budget requires it. Select at least 8 GiB of gp3 root storage if the team will build the frontend on the instance.

In the EC2 console:

1. Choose **Launch instance**.
2. Name it `foodflow-production`.
3. Select **Ubuntu Server 24.04 LTS, 64-bit x86**.
4. Select `t3.micro` or `t2.micro`.
5. Choose the VPC and subnet represented by `VPC_ID` and `SUBNET_ID`.
6. Select or create the key pair represented by `KEY_NAME`.
7. Select the security group created above.
8. Under advanced details, set **IAM instance profile** to `FoodFlowEC2Profile`.
9. Launch and record the public IPv4 address or associate an Elastic IP.

The same launch can be scripted after setting an Ubuntu AMI ID for the region:

```bash
export AMI_ID=ami-REPLACE_WITH_UBUNTU_24_04_AMI
export INSTANCE_ID="$(aws ec2 run-instances \
  --profile "$AWS_PROFILE" \
  --image-id "$AMI_ID" \
  --instance-type t3.micro \
  --key-name "$KEY_NAME" \
  --security-group-ids "$SG_ID" \
  --subnet-id "$SUBNET_ID" \
  --iam-instance-profile Name=FoodFlowEC2Profile \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=16,VolumeType=gp3,DeleteOnTermination=true}' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=foodflow-production}]' \
  --query 'Instances[0].InstanceId' --output text)"
aws ec2 wait instance-running --profile "$AWS_PROFILE" --instance-ids "$INSTANCE_ID"
```

## 5. Install the server toolchain

SSH into the instance using the private key associated with the selected key pair.

```bash
ssh -i /path/to/foodflow-ec2-key.pem ubuntu@PUBLIC_IP
```

Run the following on the instance:

```bash
sudo apt-get update
sudo apt-get install -y git nginx python3-venv python3-pip curl build-essential
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt-get install -y nodejs
sudo corepack enable
sudo corepack prepare pnpm@11.25.0 --activate
sudo mkdir -p /opt/foodflow
sudo chown -R ubuntu:www-data /opt/foodflow
cd /opt/foodflow
git clone YOUR_REPOSITORY_URL .
```

If the repository is private, clone it with a short-lived deploy credential or copy the checked-out files through an approved private channel. Do not put a GitHub token in the systemd unit or application `.env` file.

Install backend and frontend dependencies, then build the React assets:

```bash
cd /opt/foodflow
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r backend/requirements.txt
pnpm --dir frontend install
pnpm --dir frontend run build
```

## 6. Create the DynamoDB tables and SNS topic

Run the provisioning script from a trusted operator shell or from the EC2 host after confirming the operator identity is allowed to create these resources. The EC2 runtime role intentionally cannot create tables.

```bash
cd /opt/foodflow
cp aws/.env.example aws/.env
sed -i "s/^AWS_REGION=.*/AWS_REGION=$AWS_REGION/" aws/.env
AWS_PROFILE="$AWS_PROFILE" .venv/bin/python aws/setup_aws.py | tee /tmp/foodflow-aws-resources.json
export SNS_TOPIC_ARN="$(.venv/bin/python -c 'import json; print(json.load(open("/tmp/foodflow-aws-resources.json"))["sns_topic_arn"])')"
printf 'SNS topic: %s\n' "$SNS_TOPIC_ARN"
```

When running directly on EC2, use the operator profile only for this one-time command. The application service later uses the instance profile and does not need `AWS_PROFILE`, `AWS_ACCESS_KEY_ID`, or `AWS_SECRET_ACCESS_KEY`.

## 7. Configure the application environment

Create the backend environment file. Replace `YOUR_PUBLIC_DOMAIN` only if the frontend will be deployed with a separate public API origin; the Nginx same-origin setup leaves `VITE_API_BASE_URL` empty.

```bash
cd /opt/foodflow
cat > backend/.env <<EOF
FLASK_ENV=production
FLASK_DEBUG=0
HOST=127.0.0.1
PORT=5000
JWT_SECRET=$(openssl rand -hex 32)
JWT_EXPIRES_MINUTES=120
USE_MOCK_DB=False
SEED_DEMO_DATA=False
AWS_REGION=$AWS_REGION
AWS_ENDPOINT_URL=
USERS_TABLE=foodflow_users
RESTAURANTS_TABLE=foodflow_restaurants
MENU_ITEMS_TABLE=foodflow_menu_items
ORDERS_TABLE=foodflow_orders
SNS_TOPIC_ARN=$SNS_TOPIC_ARN
EOF
chmod 640 backend/.env
chown ubuntu:www-data backend/.env
```

There are no AWS access keys in this file. boto3 discovers the EC2 role through instance metadata.

## 8. Subscribe an email or SMS endpoint to SNS

Use the topic ARN printed by the provisioning command. Email subscriptions require the recipient to click the AWS confirmation link. SMS delivery depends on the account's SMS spending, origination, and destination rules.

```bash
aws sns subscribe \
  --profile "$AWS_PROFILE" \
  --topic-arn "$SNS_TOPIC_ARN" \
  --protocol email \
  --notification-endpoint teammate@example.com

aws sns subscribe \
  --profile "$AWS_PROFILE" \
  --topic-arn "$SNS_TOPIC_ARN" \
  --protocol sms \
  --notification-endpoint '+15551234567'

aws sns list-subscriptions-by-topic \
  --profile "$AWS_PROFILE" \
  --topic-arn "$SNS_TOPIC_ARN"
```

After confirming the email subscription, run the E2E script. Each successful order status update publishes a JSON `order.status_changed` message.

## 9. Install systemd and Nginx

Copy the checked-in production configurations:

```bash
sudo cp deploy/foodflow-backend.service /etc/systemd/system/foodflow-backend.service
sudo cp deploy/nginx-foodflow.conf /etc/nginx/sites-available/foodflow
sudo ln -sfn /etc/nginx/sites-available/foodflow /etc/nginx/sites-enabled/foodflow
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable --now foodflow-backend
sudo systemctl enable --now nginx
```

Check both services:

```bash
sudo systemctl status foodflow-backend --no-pager
sudo systemctl status nginx --no-pager
curl -fsS http://127.0.0.1:5000/health
curl -fsS http://PUBLIC_IP/health
```

The first response tests Gunicorn directly. The second tests the Nginx reverse proxy. The React application is served from `/opt/foodflow/frontend/dist`.

## 10. Add HTTPS

Point a DNS A record at the Elastic IP, then run Certbot. The HTTP security-group rule can remain enabled for the ACME redirect.

```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d foodflow.example.com
sudo certbot renew --dry-run
```

After Certbot completes, verify `https://foodflow.example.com/health` and `https://foodflow.example.com/api/restaurants`.

## 11. Live demonstration checklist

```bash
cd /opt/foodflow
FOODFLOW_BASE_URL=https://foodflow.example.com \
  .venv/bin/python tests/test_e2e_flow.py
```

The script creates unique customer, restaurant, and delivery accounts. It creates a restaurant and menu item, places an order, advances the status through the restaurant workflow, claims the dispatched order, marks it delivered, and verifies the persisted status history. Check the confirmed SNS subscriber inbox or SMS handset during the run.

## Operations and troubleshooting

- `sudo journalctl -u foodflow-backend -f` shows Gunicorn and Flask errors.
- `sudo tail -f /var/log/nginx/access.log /var/log/nginx/error.log` shows proxy and static-file issues.
- `sudo systemctl restart foodflow-backend` reloads `backend/.env` after an environment change.
- `sudo nginx -t && sudo systemctl reload nginx` validates and reloads Nginx.
- A `NoCredentialsError` means the instance profile is missing or unavailable. Do not solve it by adding access keys to `.env`; inspect `FoodFlowEC2Profile` attachment and the EC2 metadata service.
