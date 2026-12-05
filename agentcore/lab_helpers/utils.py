import base64
import hashlib
import hmac
import json
import os
from typing import Any, Dict

import boto3
import yaml
from boto3.session import Session

sts_client = boto3.client("sts")

# Get AWS account details
REGION = boto3.session.Session().region_name

username = "testuser"
secret_name = "customer_support_agent"

role_name = f"CustomerSupportAssistantBedrockAgentCoreRole-{REGION}"
policy_name = f"CustomerSupportAssistantBedrockAgentCorePolicy-{REGION}"


def get_ssm_parameter(name: str, with_decryption: bool = True) -> str:
    ssm = boto3.client("ssm")

    response = ssm.get_parameter(Name=name, WithDecryption=with_decryption)

    return response["Parameter"]["Value"]

def put_ssm_parameter(
    name: str, value: str, parameter_type: str = "String", with_encryption: bool = False
) -> None:
    ssm = boto3.client("ssm")

    put_params = {
        "Name": name,
        "Value": value,
        "Type": parameter_type,
        "Overwrite": True,
    }

    if with_encryption:
        put_params["Type"] = "SecureString"

    ssm.put_parameter(**put_params)


def delete_ssm_parameter(name: str) -> None:
    ssm = boto3.client("ssm")
    try:
        ssm.delete_parameter(Name=name)
    except ssm.exceptions.ParameterNotFound:
        pass


def load_api_spec(file_path: str) -> list:
    with open(file_path, "r") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Expected a list in the JSON file")
    return data


def get_aws_region() -> str:
    session = Session()
    return session.region_name


def get_aws_account_id() -> str:
    sts = boto3.client("sts")
    return sts.get_caller_identity()["Account"]


def get_cognito_client_secret() -> str:
    client = boto3.client("cognito-idp")
    response = client.describe_user_pool_client(
        UserPoolId=get_ssm_parameter("/app/customersupport/agentcore/userpool_id"),
        ClientId=get_ssm_parameter("/app/customersupport/agentcore/machine_client_id"),
    )
    return response["UserPoolClient"]["ClientSecret"]


def read_config(file_path: str) -> Dict[str, Any]:
    """
    Read configuration from a file path. Supports JSON, YAML, and YML formats.

    Args:
        file_path (str): Path to the configuration file

    Returns:
        Dict[str, Any]: Configuration data as a dictionary

    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file format is not supported or invalid
        yaml.YAMLError: If YAML parsing fails
        json.JSONDecodeError: If JSON parsing fails
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Configuration file not found: {file_path}")

    # Get file extension to determine format
    _, ext = os.path.splitext(file_path.lower())

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            if ext == ".json":
                return json.load(file)
            elif ext in [".yaml", ".yml"]:
                return yaml.safe_load(file)
            else:
                # Try to auto-detect format by attempting JSON first, then YAML
                content = file.read()
                file.seek(0)

                # Try JSON first
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    # Try YAML
                    try:
                        return yaml.safe_load(content)
                    except yaml.YAMLError:
                        raise ValueError(
                            f"Unsupported configuration file format: {ext}. "
                            f"Supported formats: .json, .yaml, .yml"
                        )

    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in configuration file {file_path}: {e}")
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in configuration file {file_path}: {e}")
    except Exception as e:
        raise ValueError(f"Error reading configuration file {file_path}: {e}")


def save_customer_support_secret(secret_value):
    """Save a secret in AWS Secrets Manager."""
    boto_session = Session()
    region = boto_session.region_name
    secrets_client = boto3.client("secretsmanager", region_name=region)

    try:
        secrets_client.create_secret(
            Name=secret_name,
            SecretString=secret_value,
            Description="Secret containing the Cognito Configuration for the Customer Support Agent",
        )
        print("✅ Created secret")
    except secrets_client.exceptions.ResourceExistsException:
        secrets_client.update_secret(SecretId=secret_name, SecretString=secret_value)
        print("✅ Updated existing secret")
    except Exception as e:
        print(f"❌ Error saving secret: {str(e)}")
        return False
    return True


def get_customer_support_secret():
    """Get a secret value from AWS Secrets Manager."""
    boto_session = Session()
    region = boto_session.region_name
    secrets_client = boto3.client("secretsmanager", region_name=region)
    try:
        response = secrets_client.get_secret_value(SecretId=secret_name)
        return response["SecretString"]
    except Exception as e:
        print(f"❌ Error getting secret: {str(e)}")
        return None


def delete_customer_support_secret():
    """Delete a secret from AWS Secrets Manager."""
    boto_session = Session()
    region = boto_session.region_name
    secrets_client = boto3.client("secretsmanager", region_name=region)
    try:
        secrets_client.delete_secret(
            SecretId=secret_name, ForceDeleteWithoutRecovery=True
        )
        print(f"✅ Deleted secret: {secret_name}")
        return True
    except Exception as e:
        print(f"❌ Error deleting secret: {str(e)}")
        return False


def setup_cognito_user_pool():
    boto_session = Session()
    region = boto_session.region_name
    # Initialize Cognito client
    cognito_client = boto3.client("cognito-idp", region_name=region)
    try:
        # Create User Pool
        user_pool_response = cognito_client.create_user_pool(
            PoolName="MCPServerPool",
            Policies={"PasswordPolicy": {"MinimumLength": 8}},
            AdminCreateUserConfig={"AllowAdminCreateUserOnly": True},
        )
        pool_id = user_pool_response["UserPool"]["Id"]
        # Create App Client
        app_client_response = cognito_client.create_user_pool_client(
            UserPoolId=pool_id,
            ClientName="MCPServerPoolClient",
            GenerateSecret=True,
            ExplicitAuthFlows=[
                "ALLOW_USER_PASSWORD_AUTH",
                "ALLOW_REFRESH_TOKEN_AUTH",
                "ALLOW_USER_SRP_AUTH",
            ],
        )
        print(app_client_response["UserPoolClient"])
        client_id = app_client_response["UserPoolClient"]["ClientId"]
        client_secret = app_client_response["UserPoolClient"]["ClientSecret"]

        # Create User
        cognito_client.admin_create_user(
            UserPoolId=pool_id,
            Username=username,
            TemporaryPassword="Temp123!",
            MessageAction="SUPPRESS",
        )

        # Set Permanent Password
        cognito_client.admin_set_user_password(
            UserPoolId=pool_id,
            Username=username,
            Password="MyPassword123!",
            Permanent=True,
        )

        app_client_id = client_id
        key = client_secret
        message = bytes(username + app_client_id, "utf-8")
        key = bytes(key, "utf-8")
        secret_hash = base64.b64encode(
            hmac.new(key, message, digestmod=hashlib.sha256).digest()
        ).decode()

        # Authenticate User and get Access Token
        auth_response = cognito_client.initiate_auth(
            ClientId=client_id,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={
                "USERNAME": "testuser",
                "PASSWORD": "MyPassword123!",
                "SECRET_HASH": secret_hash,
            },
        )
        bearer_token = auth_response["AuthenticationResult"]["AccessToken"]
        # Output the required values
        print(f"Pool id: {pool_id}")
        print(
            f"Discovery URL: https://cognito-idp.{region}.amazonaws.com/{pool_id}/.well-known/openid-configuration"
        )
        print(f"Client ID: {client_id}")
        print(f"Bearer Token: {bearer_token}")

        # Return values if needed for further processing
        cognito_config = {
            "pool_id": pool_id,
            "client_id": client_id,
            "client_secret": client_secret,
            "secret_hash": secret_hash,
            "bearer_token": bearer_token,
            "discovery_url": f"https://cognito-idp.{region}.amazonaws.com/{pool_id}/.well-known/openid-configuration",
        }

        save_customer_support_secret(json.dumps(cognito_config))

        return cognito_config
    except Exception as e:
        print(f"Error: {e}")
        return None


def cleanup_cognito_resources(pool_id):
    """
    Delete Cognito resources including users, app clients, and user pool
    """
    try:
        # Initialize Cognito client using the same session configuration
        boto_session = Session()
        region = boto_session.region_name
        cognito_client = boto3.client("cognito-idp", region_name=region)

        if pool_id:
            try:
                # List and delete all app clients
                clients_response = cognito_client.list_user_pool_clients(
                    UserPoolId=pool_id, MaxResults=60
                )

                for client in clients_response["UserPoolClients"]:
                    print(f"Deleting app client: {client['ClientName']}")
                    cognito_client.delete_user_pool_client(
                        UserPoolId=pool_id, ClientId=client["ClientId"]
                    )

                # List and delete all users
                users_response = cognito_client.list_users(
                    UserPoolId=pool_id, AttributesToGet=["email"]
                )

                for user in users_response.get("Users", []):
                    print(f"Deleting user: {user['Username']}")
                    cognito_client.admin_delete_user(
                        UserPoolId=pool_id, Username=user["Username"]
                    )

                # Delete the user pool
                print(f"Deleting user pool: {pool_id}")
                cognito_client.delete_user_pool(UserPoolId=pool_id)

                print("Successfully cleaned up all Cognito resources")
                return True

            except cognito_client.exceptions.ResourceNotFoundException:
                print(
                    f"User pool {pool_id} not found. It may have already been deleted."
                )
                return True

            except Exception as e:
                print(f"Error during cleanup: {str(e)}")
                return False
        else:
            print("No matching user pool found")
            return True

    except Exception as e:
        print(f"Error initializing cleanup: {str(e)}")
        return False


def reauthenticate_user(client_id, client_secret):
    boto_session = Session()
    region = boto_session.region_name
    # Initialize Cognito client
    cognito_client = boto3.client("cognito-idp", region_name=region)
    # Authenticate User and get Access Token

    message = bytes(username + client_id, "utf-8")
    key = bytes(client_secret, "utf-8")
    secret_hash = base64.b64encode(
        hmac.new(key, message, digestmod=hashlib.sha256).digest()
    ).decode()

    auth_response = cognito_client.initiate_auth(
        ClientId=client_id,
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={
            "USERNAME": username,
            "PASSWORD": "MyPassword123!",
            "SECRET_HASH": secret_hash,
        },
    )
    bearer_token = auth_response["AuthenticationResult"]["AccessToken"]
    return bearer_token


def create_agentcore_runtime_execution_role():
    """Return the ARN of the agent's runtime execution role.

    The role (CustomerSupportAssistantBedrockAgentCoreRole-<region>) is
    pre-provisioned by the workshop stack, workshop-content/static/cfn/labs/agentcore.yaml,
    because participants cannot create IAM policies. Its trust and permission
    policies are documented there. The function keeps its historical name so
    the notebooks read the same.
    """
    iam = boto3.client("iam")
    try:
        role = iam.get_role(RoleName=role_name)["Role"]
    except iam.exceptions.NoSuchEntityException:
        raise RuntimeError(
            f"IAM role {role_name} not found. It is created by the workshop stack "
            "workshop-content/static/cfn/labs/agentcore.yaml; deploy that stack in this account."
        )
    print(f"ℹ Using pre-provisioned role {role_name}")
    print(f"Role ARN: {role['Arn']}")
    return role["Arn"]


def delete_agentcore_runtime_execution_role():
    """No-op kept for the cleanup notebook: the role belongs to the workshop stack."""
    print(f"ℹ Role {role_name} is managed by the workshop stack and is not deleted")


def agentcore_memory_cleanup():
    
    control_client = boto3.client('bedrock-agentcore-control',region_name=REGION)
    
    """List all memories and their associated strategies"""
    next_token = None
    
    while True:
        # Build request parameters
        params = {}
        if next_token:
            params['nextToken'] = next_token
        
        # List memories
        try:
            response = control_client.list_memories(**params)
            
            # Process each memory
            for memory in response.get('memories', []):
                memory_id = memory.get('id')
                print(f"\nMemory ID: {memory_id}")
                print(f"Status: {memory.get('status')}")
                response = control_client.delete_memory(
                    memoryId=memory_id
                )
                response = control_client.list_memories(**params)
                print(f"✅ Successfully deleted memory: {memory_id}")
                
            response = control_client.list_memories(**params)    
            # Process each memory status
            for memory in response.get('memories', []):
                memory_id = memory.get('id')
                print(f"\nMemory ID: {memory_id}")
                print(f"Status: {memory.get('status')}")
                
        except Exception as e:
            print(f"⚠️  Error getting memory details: {e}")
        
        # Check for more results
        next_token = response.get('nextToken')
        if not next_token:
            break
            
def gateway_target_cleanup():
    
    gateway_client = boto3.client(
        "bedrock-agentcore-control",
        region_name=REGION,
    )
    response = gateway_client.list_gateways()
    
    # Check if any gateways exist
    if not response.get('items'):
        print("ℹ️  No gateways found to clean up")
        return
    
    # Process each gateway
    for gateway_item in response['items']:
        gateway_id = gateway_item['gatewayId']
        print(f"🗑️  Deleting all targets for gateway: {gateway_id}")
        
        # List and delete all targets
        list_response = gateway_client.list_gateway_targets(
            gatewayIdentifier=gateway_id, maxResults=100
        )
        
        for item in list_response.get("items", []):
            target_id = item["targetId"]
            print(f"   Deleting target: {target_id}")
            gateway_client.delete_gateway_target(
                gatewayIdentifier=gateway_id, targetId=target_id
            )
            print(f"   ✅ Target {target_id} deleted")
        
        # Wait for AWS to propagate target deletions
        if list_response.get("items"):
            print(f"   ⏳ Waiting for target deletions to propagate...")
            import time
            time.sleep(5)
            
        # Delete the gateway
        print(f"🗑️  Deleting gateway: {gateway_id}")
        gateway_client.delete_gateway(gatewayIdentifier=gateway_id)
        print(f"✅ Gateway {gateway_id} deleted successfully")

def runtime_resource_cleanup():
    try:
        # Initialize AWS clients
        agentcore_control_client = boto3.client("bedrock-agentcore-control", region_name=REGION)
        ecr_client = boto3.client("ecr", region_name=REGION)
        
        # Delete the AgentCore Runtime
        # print("  🗑️  Deleting AgentCore Runtime...")
        runtimes = agentcore_control_client.list_agent_runtimes()
        for runtime in runtimes['agentRuntimes']:        
            response = agentcore_control_client.delete_agent_runtime(
                agentRuntimeId=runtime['agentRuntimeId']
            )
            print(f"  ✅ Agent runtime deleted: {response['status']}")
        
        # Delete the ECR repository
        print("  🗑️  Deleting ECR repository...")
        repositories = ecr_client.describe_repositories()
        for repo in repositories['repositories']:
            if 'bedrock-agentcore-customer_support_agent' in repo['repositoryName']:
                ecr_client.delete_repository(
                    repositoryName=repo['repositoryName'],
                    force=True
                )
                print(f"  ✅ ECR repository deleted: {repo['repositoryName']}")
      
    
    except Exception as e:
        print(f"  ⚠️  Error during runtime cleanup: {e}")

def delete_observability_resources():
    # Configuration
    log_group_name = "agents/customer-support-assistant-logs"
    log_stream_name = "default"
    
    logs_client = boto3.client("logs", region_name=REGION)
    
    # Delete log stream first (must be done before deleting log group)
    try:
        print(f"  🗑️  Deleting log stream '{log_stream_name}'...")
        logs_client.delete_log_stream(
            logGroupName=log_group_name, logStreamName=log_stream_name
        )
        print(f"  ✅ Log stream '{log_stream_name}' deleted successfully")
    except Exception as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            print(f"  ℹ️  Log stream '{log_stream_name}' doesn't exist")
        else:
            print(f"  ⚠️  Error deleting log stream: {e}")
    
    # Delete log group
    try:
        print(f"  🗑️  Deleting log group '{log_group_name}'...")
        logs_client.delete_log_group(logGroupName=log_group_name)
        print(f"  ✅ Log group '{log_group_name}' deleted successfully")
    except Exception as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            print(f"  ℹ️  Log group '{log_group_name}' doesn't exist")
        else:
            print(f"  ⚠️  Error deleting log group: {e}")

def local_file_cleanup():
    # List of files to clean up
    files_to_delete = [
        "Dockerfile",
        ".dockerignore",
        ".bedrock_agentcore.yaml",
        "customer_support_agent.py",
        "agent_runtime.py",
    ]
    
    deleted_files = []
    missing_files = []

    for file in files_to_delete:
        if os.path.exists(file):
            try:
                os.unlink(file)
                deleted_files.append(file)
                print(f"  ✅ Deleted {file}")
            except Exception as e:
                print(f"  ⚠️  Error deleting {file}: {e}")
        else:
            missing_files.append(file)
    
    if deleted_files:
        print(f"\n📁 Successfully deleted {len(deleted_files)} files")
    if missing_files:
        print(f"ℹ️  {len(missing_files)} files were already missing: {', '.join(missing_files)}")


def policy_engine_cleanup():
    """Clean up AgentCore Policy Engine and associated policies"""
    agentcore_client = boto3.client("bedrock-agentcore-control", region_name=REGION)
    
    try:
        response = agentcore_client.list_policy_engines()
        engines = response.get('policyEngines', [])
        
        if not engines:
            print("ℹ️  No Policy Engines found to clean up")
        else:
            for engine in engines:
                engine_id = engine.get('policyEngineId')
                engine_name = engine.get('name', 'unknown')
                print(f"🗑️  Deleting Policy Engine: {engine_name} ({engine_id})")
                
                # Delete all policies in the engine first
                try:
                    policies_response = agentcore_client.list_policies(policyEngineId=engine_id)
                    for policy in policies_response.get('policies', []):
                        policy_id = policy.get('policyId')
                        policy_name = policy.get('name', 'unknown')
                        print(f"   Deleting policy: {policy_name} ({policy_id})")
                        agentcore_client.delete_policy(
                            policyEngineId=engine_id,
                            policyId=policy_id
                        )
                        print(f"   ✅ Policy {policy_name} deleted")
                except Exception as e:
                    print(f"   ⚠️  Error deleting policies: {e}")
                
                # Delete the policy engine
                agentcore_client.delete_policy_engine(policyEngineId=engine_id)
                print(f"✅ Policy Engine {engine_name} deleted")
                
    except Exception as e:
        print(f"⚠️  Error during policy engine cleanup: {e}")
    
    # Clean up SSM parameters
    print("🗑️  Cleaning up Policy SSM parameters...")
    delete_ssm_parameter("/app/customersupport/agentcore/policy_engine_id")
    delete_ssm_parameter("/app/customersupport/agentcore/policy_engine_arn")
    print("✅ Policy SSM parameters cleaned up")


def evaluation_config_cleanup():
    """Clean up AgentCore Online Evaluation configurations"""
    agentcore_client = boto3.client("bedrock-agentcore-control", region_name=REGION)
    
    try:
        response = agentcore_client.list_online_evaluation_configs()
        configs = response.get('onlineEvaluationConfigs', [])
        
        if not configs:
            print("ℹ️  No Online Evaluation Configs found to clean up")
        else:
            for config in configs:
                config_id = config.get('onlineEvaluationConfigId')
                config_name = config.get('onlineEvaluationConfigName', 'unknown')
                print(f"🗑️  Deleting Online Evaluation Config: {config_name} ({config_id})")
                agentcore_client.delete_online_evaluation_config(
                    onlineEvaluationConfigId=config_id
                )
                print(f"✅ Evaluation config {config_name} deleted")
                
    except Exception as e:
        print(f"⚠️  Error during evaluation config cleanup: {e}")
