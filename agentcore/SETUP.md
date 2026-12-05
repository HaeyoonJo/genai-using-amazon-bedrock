# AgentCore Labs Setup Guide

## Quick Start

**Step 1: Verify the workshop infrastructure**

The infrastructure for labs 3-7 is pre-provisioned in the account by the workshop
stack `workshop-content/static/cfn/labs/agentcore.yaml` (Workshop Studio deploys
it with the event; the regression pipeline deploys it before the tests). Nothing
to run; open `lab-01-create-an-agent.ipynb` and execute the "Workshop
infrastructure" cell near the top to confirm the stack is in place.

**What the stack provides:**
- AWS Lambda functions (warranty check, web search)
- DynamoDB tables (warranty data, customer profiles)
- IAM roles (Gateway, Runtime, Lambda execution, runtime deployment, CodeBuild, online evaluation)
- Amazon Cognito User Pool (authentication)
- SSM Parameters (configuration storage)

**Step 2: Proceed Through Labs**

Once infrastructure is deployed, proceed through labs in order:
- Lab 1: Create Agent (no infrastructure needed)
- Lab 2: Add Memory (creates memory resources on-demand)
- Lab 3: Add Gateway (requires Lab 1 infrastructure)
- Lab 4: Deploy Runtime (requires Lab 1 infrastructure)
- Lab 5: Build Frontend (requires Lab 1 infrastructure)

## Infrastructure Dependencies

| Lab | Requires Infrastructure | Notes |
|-----|------------------------|-------|
| Lab 1 | ❌ No | Uses only local tools |
| Lab 2 | ⚠️ Optional | Creates Memory resources on-demand |
| Lab 3 | ✅ Yes | Needs Lambda, Cognito, DynamoDB |
| Lab 4 | ✅ Yes | Needs IAM roles, Lambda |
| Lab 5 | ✅ Yes | Needs all resources |

## Troubleshooting

### "Parameter not found" errors in Lab 3+
**Solution:** The workshop stack is not deployed in this account. Deploy `workshop-content/static/cfn/labs/agentcore.yaml` (see the Lab 1 verification cell for the parameters it publishes).

### "Stack already exists" error
**Solution:** Infrastructure is already deployed. Continue with labs.

### Deployment fails
**Solution:** Check:
- AWS credentials are configured (`aws sts get-caller-identity`)
- You have permissions to create CloudFormation stacks
- Region supports Amazon Bedrock (us-east-1, us-west-2, etc.)

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│  Lab 1: Local Agent (No Infrastructure)                     │
│  ┌──────────┐                                               │
│  │  Agent   │ ──> Local Tools                               │
│  └──────────┘                                               │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Lab 2: Agent + Memory (Creates on-demand)                   │
│  ┌──────────┐      ┌─────────────────┐                     │
│  │  Agent   │ ───> │ AgentCore Memory│                     │
│  └──────────┘      └─────────────────┘                     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Lab 3+: Full Infrastructure (workshop stack)                 │
│  ┌──────────┐      ┌─────────────────┐                     │
│  │  Agent   │ ───> │ AgentCore Gateway│                    │
│  └──────────┘      └─────────────────┘                     │
│                            │                                 │
│                            ├──> Lambda (Tools)               │
│                            ├──> DynamoDB (Data)              │
│                            └──> Cognito (Auth)               │
└─────────────────────────────────────────────────────────────┘
```