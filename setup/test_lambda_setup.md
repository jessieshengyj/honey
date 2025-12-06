# Instructions to set up testing Lambda

## Create Lambda
1. Navigate to Lambda.
2. Click **Create function**.
3. Set name to LambdaTest.
4. Set runtime to Python 3.14.
5. Click **Create function**.
6. Deploy code for any test under `/capstone-vkjld/test/` directory.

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
				"lambda:InvokeFunction"
			],
			"Resource": <INSERT_ARN_OF_LAMBDA_FOR_PROCESS_LOGS>
		}
	]
}
```
8. Click **Next**.
9. Give a name and save.
10. Click **Add permissions → Create inline policy**. We will add another permission for DynamoDB.
11.  For the service, choose **DynamoDB**.
12.  Select **All DynamoDB actions**.
13.  For resources, select **All**.
14.  Name the policy.
15.  Save the policy.

## Run test
1. Go to **Test** tab.
2. Run test using **Test** button.
