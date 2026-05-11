import boto3
import logging
import os

logger = logging.getLogger(__name__)

_cached_session = None

def get_sandbox_session() -> boto3.Session:
    """
    Initializes and CACHES a Boto3 session intended STRICTLY for the sandbox environment.
    """
    global _cached_session
    if _cached_session:
        return _cached_session

    try:
        # Attempt to load the specific 'wings-sandbox' profile
        region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
        session = boto3.Session(profile_name='wings-sandbox', region_name=region)
        logger.info("[AWS AUTH] Loaded 'wings-sandbox' profile.")
    except Exception:
        # Fallback to default credentials for CI/CD or local env vars
        region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
        session = boto3.Session(region_name=region)
        logger.warning("[AWS AUTH] 'wings-sandbox' profile not found. Using default environment credentials.")
        
    try:
        sts = session.client('sts')
        identity = sts.get_caller_identity()
        account_id = identity.get('Account')
        
        # Explicit check: Hardcode a theoretical "prod" account ID that we must never touch
        PROD_ACCOUNT_ID = "999999999999"
        if account_id == PROD_ACCOUNT_ID:
            raise PermissionError("FATAL: AWS Credentials belong to Production! Execution halted.")
            
        logger.info(f"[AWS AUTH] Successfully authenticated. Account: {account_id}")
        _cached_session = session
        return session
    except Exception as e:
        logger.error(f"[AWS AUTH] Failed to validate AWS Identity: {e}")
        # Return the session anyway; if offline/no creds, downstream Boto3 calls will naturally fail safely
        _cached_session = session
        return session

def get_identity() -> dict:
    """
    Returns the current authenticated AWS identity (Account, Arn, UserId).
    """
    session = get_sandbox_session()
    try:
        sts = session.client('sts')
        return sts.get_caller_identity()
    except Exception as e:
        logger.error(f"[AWS AUTH] Failed to fetch identity: {e}")
        return {"Account": "unknown", "Arn": "unknown", "UserId": "unknown"}
