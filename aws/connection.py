import os
import aioboto3
import logging

logger = logging.getLogger(__name__)

class AsyncAWSConnection:
    """
    Handles zero-trust, cross-account, read-only connections to AWS.
    Utilizes aioboto3 to ensure low-latency async operations.
    """
    def __init__(self, target_account_id: str, role_name: str = "WINGSReadOnlyRole", region: str = "us-east-1"):
        self.target_account_id = target_account_id
        self.role_name = role_name
        self.region = region
        self.role_arn = f"arn:aws:iam::{self.target_account_id}:role/{self.role_name}"
        self.session = aioboto3.Session()

    async def _get_assumed_credentials(self):
        """
        Assumes the specified read-only role in the target AWS account.
        """
        async with self.session.client("sts", region_name=self.region) as sts:
            try:
                response = await sts.assume_role(
                    RoleArn=self.role_arn,
                    RoleSessionName="WINGSAgentSession"
                )
                return response['Credentials']
            except Exception as e:
                logger.error(f"Failed to assume role {self.role_arn}: {e}")
                raise

    async def get_client(self, service_name: str):
        """
        Returns an async boto3 client configured with the assumed role credentials.
        Always ensure read-only actions are used with this client.
        """
        creds = await self._get_assumed_credentials()
        return self.session.client(
            service_name,
            region_name=self.region,
            aws_access_key_id=creds['AccessKeyId'],
            aws_secret_access_key=creds['SecretAccessKey'],
            aws_session_token=creds['SessionToken']
        )
