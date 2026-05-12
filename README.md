# Serverless Performance Analysis System: Adaptive Latency Optimization in AWS Lambda

This repository contains a complete AWS Serverless system for analyzing and implementing latency optimization techniques, with adaptive prewarming and in-memory caching strategies to mitigate cold start penalties in Lambda functions.

---

## Table of Contents
- [Overview](#overview)
- [Research Findings](#research-findings)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Deployment Steps](#deployment-steps)
- [Results & Analysis](#results--analysis)
- [Conclusion](#conclusion)

---

## Overview

Serverless computing has significantly reduced infrastructure management overhead, but cold start latency remains a dominant bottleneck, often accounting for over 70% of total response times in sporadic workloads. This project implements an adaptive prewarming and caching system on AWS Lambda that anticipates burst loads and proactively scales warm execution environments, while minimizing unnecessary prewarming during low-traffic periods.

---

## Research Findings

### Abstract
This study implements an adaptive prewarming and caching system on AWS Lambda. By analyzing CloudWatch metrics dynamically, the system anticipates burst loads and proactively scales warm execution environments, while minimizing unnecessary prewarming during low-traffic periods.

### Architecture & Infrastructure

The baseline system was constructed using AWS Serverless Application Model (SAM):
- **Database**: Amazon DynamoDB (`TestData` table)
- **Main Lambda Function**: Node.js 20.x on ARM64 architecture, acting as the primary compute layer with an in-memory global cache
- **API Gateway**: REST API for invoking the Main Lambda
- **Prewarm Controller**: A secondary Lambda function triggered periodically by Amazon EventBridge (every 1 minute) to analyze AWS CloudWatch metrics and determine the current invocation rate

**System Architecture Diagram:**

![System Architecture](arch_diagram.png)

### Implementation of Optimization Strategies

#### A. Adaptive Prewarming
The `PrewarmController` retrieves the `Invocations` metric for the last 60 seconds from CloudWatch:
- **High Load Trigger**: If the rate exceeds 10 requests per second, the Controller invokes the Main Lambda concurrently (with a specialized `{"warmup": true}` payload) to instantiate and keep warm multiple execution environments
- **Low Load Trigger**: If the rate drops below 2 requests per second, prewarming is disabled, allowing environments to naturally spin down to save costs

**Logic Flow Diagram:**

![Logic Flowchart](logic_flowchart.png)

#### B. Lightweight Function Optimization
- The Main Lambda uses the Node.js runtime, chosen for its fast initialization times compared to Java or .NET
- The `ARM64` architecture was utilized to improve price-performance
- Dependencies were minimized by relying entirely on the built-in AWS SDK v3

#### C. In-Memory Caching
The Main Lambda maintains a global state variable across warm invocations. Data retrieved from DynamoDB is cached in memory. Subsequent warm invocations retrieve the data instantly, entirely bypassing the database network call.

---

## Prerequisites
- Node.js (v18 or v20)
- Python 3.8+ (with `requests`, `pandas`, `matplotlib` installed)
- AWS CLI or AWS SAM CLI installed and configured (`aws configure`)

---

## Deployment Steps

1. **Deploy the Infrastructure**
   You can deploy this via AWS Serverless Application Model (SAM) or pure CloudFormation.

   Using SAM (Recommended):
   ```bash
   sam build
   sam deploy --guided
   ```

   Using CloudFormation:
   First, package the Lambda source files:
   ```bash
   aws cloudformation package --template-file template.yaml --s3-bucket YOUR_S3_BUCKET_NAME --output-template-file packaged.yaml
   ```
   Then deploy:
   ```bash
   aws cloudformation deploy --template-file packaged.yaml --stack-name ServerlessOptimizationStack --capabilities CAPABILITY_IAM
   ```

2. **Seed DynamoDB**
   Add the test record to the newly created DynamoDB table:
   ```bash
   aws dynamodb put-item --table-name TestData --item '{"id": {"S": "1"}, "data": {"S": "Hello from DynamoDB!"}}'
   ```

3. **Run Load Tests**
   Use the Python load testing script. Pass the `ApiUrl` obtained from the CloudFormation Outputs:
   ```bash
   pip install requests pandas matplotlib
   cd scripts
   python load_test.py "https://<api-id>.execute-api.<region>.amazonaws.com/Prod/getData"
   ```

4. **Generate the Graphs**
   After the load test completes and `results.csv` is populated, run:
   ```bash
   python plot_latency.py
   ```
   This generates `latency_graph.png` and other analysis graphs.

---

## Results & Analysis

### Measurement and Performance Metrics

A multithreaded load tester (`scripts/load_test.py`) was used to simulate realistic traffic patterns:

1. **Low Load (1 req/sec)**: Triggered initial cold starts. Average latency was significantly higher due to initialization overhead
2. **Burst Load (20 req/sec)**: Triggered the Prewarm Controller, which spawned warm execution environments
3. **Optimized State**: Subsequent requests were served by pre-warmed environments with in-memory caching. Latency dropped by ~80-90% for warm cached requests compared to baseline cold starts

**Latency Performance Comparison:**

![Latency Graph](latency_graph.png)

**Cost vs Performance Analysis:**

![Cost Comparison](cost_comparison.png)

![Cumulative Cost Analysis](cumulative_cost_analysis.png)

**Detailed Comparison Results:**

![Comparison Analysis](comparison_analysis.png)

---

## Conclusion

The implementation confirms the hypothesis: static prewarming is inefficient, whereas threshold-based adaptive prewarming successfully balances performance and resource consumption. The combination of lightweight deployment, architecture selection (ARM64), global-state caching, and adaptive scaling effectively mitigates the serverless cold start penalty.

### Key Takeaways:
- **Adaptive prewarming** reduces cold start latency by 80-90% during burst loads
- **In-memory caching** eliminates database round-trip delays for subsequent requests
- **ARM64 architecture** provides cost-effective compute without sacrificing performance
- **Dynamic load monitoring** ensures optimal resource utilization and cost efficiency

---

## Project Structure

```
.
├── src/
│   ├── getData.js              # Main Lambda function
│   └── prewarmController.js    # Prewarm orchestration Lambda
├── scripts/
│   ├── load_test.py           # Load testing utility
│   ├── plot_latency.py         # Latency visualization
│   ├── plot_comparison.py      # Comparison chart generation
│   └── generate_report.py      # Report generation
├── template.yaml              # SAM template
├── packaged.yaml              # Packaged CloudFormation template
├── results.csv                # Load test results
└── README.md                  # This file
```

---

## License

This project is part of a 2026 research initiative on serverless optimization techniques.
