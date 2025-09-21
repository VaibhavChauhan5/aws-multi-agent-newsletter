# AWS Deployment Guide for AI Newsletter Generator

This guide provides step-by-step instructions for deploying the AI Newsletter Generator to AWS using Docker, ECR, Lambda, and S3.

## 📋 Prerequisites

- AWS CLI installed and configured
- Docker installed
- AWS account with appropriate permissions
- Basic knowledge of AWS services

## 🏗️ Architecture Overview

```
CSV Files (S3) → Lambda Function (Container) → HTML Newsletter (S3)
                       ↓
                 Bedrock (Claude AI)
```

## 🚀 Deployment Steps

### Step 1: Setup AWS Resources

#### 1.1 Create S3 Buckets

```bash
# Create input bucket for CSV files
aws s3 mb s3://your-newsletter-input-bucket --region us-east-1

# Create output bucket for generated newsletters
aws s3 mb s3://your-newsletter-output-bucket --region us-east-1
```

#### 1.2 Configure S3 Bucket Policies

For the input bucket, create a policy that allows Lambda to read:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:role/your-lambda-role"
            },
            "Action": [
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::your-newsletter-input-bucket",
                "arn:aws:s3:::your-newsletter-input-bucket/*"
            ]
        }
    ]
}
```

For the output bucket, allow Lambda to write:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::YOUR_ACCOUNT_ID:role/your-lambda-role"
            },
            "Action": [
                "s3:PutObject",
                "s3:PutObjectAcl"
            ],
            "Resource": "arn:aws:s3:::your-newsletter-output-bucket/*"
        }
    ]
}
```

### Step 2: Create IAM Role for Lambda

#### 2.1 Create Trust Policy

Create `lambda-trust-policy.json`:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "lambda.amazonaws.com"
            },
            "Action": "sts:AssumeRole"
        }
    ]
}
```

#### 2.2 Create IAM Role

```bash
aws iam create-role \
    --role-name newsletter-lambda-role \
    --assume-role-policy-document file://lambda-trust-policy.json
```

#### 2.3 Create Permission Policy

Create `lambda-permissions.json`:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents"
            ],
            "Resource": "arn:aws:logs:*:*:*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::your-newsletter-input-bucket",
                "arn:aws:s3:::your-newsletter-input-bucket/*"
            ]
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:PutObjectAcl"
            ],
            "Resource": "arn:aws:s3:::your-newsletter-output-bucket/*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel"
            ],
            "Resource": "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0"
        }
    ]
}
```

#### 2.4 Attach Policy to Role

```bash
aws iam put-role-policy \
    --role-name newsletter-lambda-role \
    --policy-name newsletter-lambda-permissions \
    --policy-document file://lambda-permissions.json
```

### Step 3: Enable AWS Bedrock

#### 3.1 Request Model Access

1. Go to AWS Bedrock console
2. Navigate to "Model access" in the left sidebar
3. Click "Enable specific models"
4. Find "Claude 3.5 Sonnet" and request access
5. Wait for approval (usually instant for Claude models)

### Step 4: Build and Push Docker Image

#### 4.1 Create ECR Repository

```bash
aws ecr create-repository --repository-name newsletter-generator --region us-east-1
```

#### 4.2 Get Login Token

```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com
```

#### 4.3 Build Docker Image

```bash
docker build -t newsletter-generator .
```

#### 4.4 Tag and Push Image

```bash
# Tag the image
docker tag newsletter-generator:latest YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/newsletter-generator:latest

# Push to ECR
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/newsletter-generator:latest
```

### Step 5: Create Lambda Function

#### 5.1 Create Lambda Function

```bash
aws lambda create-function \
    --function-name newsletter-generator \
    --role arn:aws:iam::YOUR_ACCOUNT_ID:role/newsletter-lambda-role \
    --code ImageUri=YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/newsletter-generator:latest \
    --package-type Image \
    --timeout 900 \
    --memory-size 1024 \
    --environment Variables='{
        "INPUT_BUCKET":"your-newsletter-input-bucket",
        "OUTPUT_BUCKET":"your-newsletter-output-bucket",
        "AWS_REGION":"us-east-1",
        "LLM_MODEL":"anthropic.claude-3-5-sonnet-20240620-v1:0"
    }' \
    --region us-east-1
```

#### 5.2 Update Function Configuration (if needed)

```bash
# Increase timeout for complex newsletters
aws lambda update-function-configuration \
    --function-name newsletter-generator \
    --timeout 900 \
    --memory-size 1024
```

### Step 6: Test the Deployment

#### 6.1 Upload Sample Data

```bash
aws s3 cp sample_data.csv s3://your-newsletter-input-bucket/
```

#### 6.2 Test Lambda Function

```bash
aws lambda invoke \
    --function-name newsletter-generator \
    --payload '{}' \
    response.json

cat response.json
```

#### 6.3 Check Output

```bash
aws s3 ls s3://your-newsletter-output-bucket/
```

## 🔄 Setting Up Automation

### Option 1: EventBridge Scheduled Rule

Create a rule to run newsletter generation daily:

```bash
# Create EventBridge rule
aws events put-rule \
    --name newsletter-daily \
    --schedule-expression "cron(0 9 * * ? *)" \
    --description "Daily newsletter generation"

# Add Lambda target
aws events put-targets \
    --rule newsletter-daily \
    --targets "Id"="1","Arn"="arn:aws:lambda:us-east-1:YOUR_ACCOUNT_ID:function:newsletter-generator"

# Grant permission to EventBridge
aws lambda add-permission \
    --function-name newsletter-generator \
    --statement-id newsletter-daily-trigger \
    --action lambda:InvokeFunction \
    --principal events.amazonaws.com \
    --source-arn arn:aws:events:us-east-1:YOUR_ACCOUNT_ID:rule/newsletter-daily
```

### Option 2: S3 Event Trigger

Trigger newsletter generation when new CSV is uploaded:

```bash
# Create S3 notification configuration
aws s3api put-bucket-notification-configuration \
    --bucket your-newsletter-input-bucket \
    --notification-configuration '{
        "LambdaConfigurations": [
            {
                "Id": "csv-upload-trigger",
                "LambdaFunctionArn": "arn:aws:lambda:us-east-1:YOUR_ACCOUNT_ID:function:newsletter-generator",
                "Events": ["s3:ObjectCreated:*"],
                "Filter": {
                    "Key": {
                        "FilterRules": [
                            {
                                "Name": "suffix",
                                "Value": ".csv"
                            }
                        ]
                    }
                }
            }
        ]
    }'

# Grant S3 permission to invoke Lambda
aws lambda add-permission \
    --function-name newsletter-generator \
    --statement-id s3-trigger \
    --action lambda:InvokeFunction \
    --principal s3.amazonaws.com \
    --source-arn arn:aws:s3:::your-newsletter-input-bucket
```

## 🔧 Updating the Function

### Update Code

```bash
# Rebuild and push new image
docker build -t newsletter-generator .
docker tag newsletter-generator:latest YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/newsletter-generator:latest
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/newsletter-generator:latest

# Update Lambda function
aws lambda update-function-code \
    --function-name newsletter-generator \
    --image-uri YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/newsletter-generator:latest
```

### Update Environment Variables

```bash
aws lambda update-function-configuration \
    --function-name newsletter-generator \
    --environment Variables='{
        "INPUT_BUCKET":"your-newsletter-input-bucket",
        "OUTPUT_BUCKET":"your-newsletter-output-bucket",
        "AWS_REGION":"us-east-1",
        "LLM_MODEL":"anthropic.claude-3-5-sonnet-20240620-v1:0"
    }'
```

## 📊 Monitoring and Logging

### CloudWatch Logs

View function logs:

```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/newsletter-generator
```

### CloudWatch Metrics

Monitor function performance in AWS Console:
- Duration
- Memory utilization
- Error rate
- Invocation count

## 🔒 Security Best Practices

1. **Least Privilege**: Grant minimal required permissions
2. **VPC**: Consider running Lambda in VPC for additional security
3. **Encryption**: Enable S3 bucket encryption
4. **Access Logging**: Enable S3 access logging
5. **Resource Policies**: Use resource-based policies for fine-grained control

## 💰 Cost Optimization

1. **Right-sizing**: Adjust Lambda memory based on usage
2. **Timeout**: Set appropriate timeout to avoid unnecessary charges
3. **S3 Storage Class**: Use appropriate storage class for outputs
4. **Bedrock Usage**: Monitor API call costs

## 🐛 Troubleshooting

### Common Issues

1. **Timeout**: Increase Lambda timeout for large datasets
2. **Memory**: Increase memory allocation if seeing OOM errors
3. **Permissions**: Verify IAM roles and S3 bucket policies
4. **Bedrock Access**: Ensure model access is enabled

### Debug Commands

```bash
# Check Lambda logs
aws logs tail /aws/lambda/newsletter-generator --follow

# Test function locally with Docker
docker run -p 9000:8080 newsletter-generator:latest

# Manual test
curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" -d '{}'
```

## ✅ Verification Checklist

- [ ] S3 buckets created and configured
- [ ] IAM role created with proper permissions
- [ ] Bedrock model access enabled
- [ ] Docker image built and pushed to ECR
- [ ] Lambda function created and configured
- [ ] Test data uploaded and function tested
- [ ] Monitoring and logging configured
- [ ] Automation rules set up (optional)

## 📞 Support

For deployment issues:
1. Check AWS CloudWatch logs
2. Verify IAM permissions
3. Test components individually
4. Review AWS service quotas and limits

---

**Note**: Replace `YOUR_ACCOUNT_ID` with your actual AWS account ID and bucket names with your chosen names throughout this guide.