import os
import boto3

lambda_client = boto3.client("lambda")

def lambda_handler(event, context):
    target_function_name = event["target_function_name"]
    env_key = event["env_key"]
    env_value = event["env_value"]

    # Step 1 — Fetch current configuration
    current_config = lambda_client.get_function_configuration(
        FunctionName=target_function_name
    )

    current_env = current_config.get("Environment", {}).get("Variables", {})

    # Step 2 — Modify the environment variables in memory
    if env_key in current_env and current_env[env_key]:
        current_env[env_key] = f"{current_env[env_key]},{env_value}"
    else:
        current_env[env_key] = env_value

    # Step 3 — Push the update
    response = lambda_client.update_function_configuration(
        FunctionName=target_function_name,
        Environment={"Variables": current_env}
    )

    return {
        "status": "updated",
        "target": target_function_name,
        "env_vars": current_env,
        "lambda_update_state": response["LastUpdateStatus"]
    }
