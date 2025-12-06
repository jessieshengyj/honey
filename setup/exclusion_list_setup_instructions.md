# Instructions to set up guardrail for excluding developer IPs

## Create Lambda
1. Navigate to Lambda.
2. Click **Create function**.
3. Set name to LambdaEditEnvVar.
4. Set runtime to Python 3.14.
5. Click **Create function**.
6. Deploy code from [edit_env_var.py](../LambdaCode/edit_env_var.py).

## Set up permissions
1. Go to **Configuration** tab.
2. Go to **permissions**.
3. Click on the **role name**.
4. Click **Add permission**.
5. Click **Create inline policy**.
6. Switch to JSON format.
7. Enter
```
{
	"Version": "2012-10-17",
	"Statement": [
		{
			"Effect": "Allow",
			"Action": [
				"lambda:GetFunctionConfiguration",
				"lambda:UpdateFunctionConfiguration"
			],
			"Resource": <INSERT_ARN_OF_LAMBDA_WITH_ENV_VAR>
		}
	]
}
```
8. Click **Next**.
9. Give a name and save.

## Add IP address
1. Go to **Test** tab.
2. Paste into JSON.
```
{
  "target_function_name": <TARGET_LAMBDA_NAME>,
  "env_key": <ENVIRONMENT_VAR_NAME>,
  "env_value": "20.75.131.220/32"
}
```
3. Provide event name and save test.
4. Run test using **Test** button.
