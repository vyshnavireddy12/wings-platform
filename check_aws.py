import os
from dotenv import load_dotenv
import boto3

load_dotenv()
try:
    session = boto3.Session(
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
    )
    sts = session.client('sts')
    identity = sts.get_caller_identity()
    print(f"Connected successfully to Account: {identity['Account']}")
except Exception as e:
    print(f"Error connecting: {e}")
