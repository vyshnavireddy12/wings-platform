import boto3
import os
from dotenv import load_dotenv

def test_connectivity():
    load_dotenv()
    print("Testing AWS Connectivity...")
    print(f"AWS_ACCESS_KEY_ID: {os.environ.get('AWS_ACCESS_KEY_ID')[:5]}...{os.environ.get('AWS_ACCESS_KEY_ID')[-5:]}")
    print(f"AWS_DEFAULT_REGION: {os.environ.get('AWS_DEFAULT_REGION')}")
    
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print(f"✅ STS Identity: {identity.get('Arn')}")
        print(f"✅ Account: {identity.get('Account')}")
    except Exception as e:
        print(f"❌ STS Identity failed: {e}")

    try:
        region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
        ec2 = boto3.client('ec2', region_name=region)
        res = ec2.describe_regions()
        print(f"✅ EC2 describe_regions successful. Found {len(res.get('Regions', []))} regions.")
    except Exception as e:
        print(f"❌ EC2 describe_regions failed: {e}")

    try:
        s3 = boto3.client('s3')
        res = s3.list_buckets()
        print(f"✅ S3 list_buckets successful. Found {len(res.get('Buckets', []))} buckets.")
    except Exception as e:
        print(f"❌ S3 list_buckets failed: {e}")

if __name__ == "__main__":
    test_connectivity()
