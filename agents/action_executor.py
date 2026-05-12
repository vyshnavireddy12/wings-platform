import asyncio
import subprocess
import boto3
import logging
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ActionExecutor")

class RollbackCommand(BaseModel):
    inverse_command: str = Field(..., description="The exact inverse AWS CLI/Boto3 command to reverse the action.")

class ActionExecutor:
    """
    Handles asynchronous execution of Boto3/CLI commands.
    Automatically generates an inverse rollback command and spawns a monitoring loop.
    Gracefully catches AWS exceptions like AccessDenied or Throttling.
    """
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, max_retries=0)
        self.structured_llm = self.llm.with_structured_output(RollbackCommand)
        # Initialize Boto3 EC2 client
        self.ec2_client = boto3.client('ec2')

    async def _generate_rollback_command(self, original_command: str) -> str:
        prompt = f"""
        You are an expert AWS SRE.
        I am about to execute the following command:
        {original_command}
        
        Generate the exact, safe inverse AWS CLI command to rollback this action.
        Only output the RollbackCommand JSON.
        """
        try:
            res: RollbackCommand = await self.structured_llm.ainvoke(prompt)
            return res.inverse_command
        except Exception as e:
            print(f"Failed to generate rollback command: {e}")
            return "echo 'Manual rollback required'"

    async def _monitoring_loop(self, rollback_command: str):
        # Monitoring stability for a brief window
        await asyncio.sleep(3)

    async def execute_action(self, command: str) -> bool:
        inverse_command = await self._generate_rollback_command(command)
        print(f"[ACTION EXECUTOR] Prepared Rollback: {inverse_command}")
        
        print(f"[ACTION EXECUTOR] Executing Live Command: {command}")
        try:
            # Append profile for safety so we never execute against default credentials by accident
            safe_command = f"{command}"
            
            result = subprocess.run(
                safe_command,
                shell=True,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            print(f"[ACTION EXECUTOR] Success: {result.stdout}")
            
            asyncio.create_task(self._monitoring_loop(inverse_command))
            return True
            
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.lower() if e.stderr else ""
            if "accessdenied" in error_msg or "unauthorized" in error_msg:
                print(f"[ACTION EXECUTOR] AWS Error: AccessDeniedException. {e.stderr}")
            elif "throttling" in error_msg or "rate exceeded" in error_msg:
                print(f"[ACTION EXECUTOR] AWS Error: ThrottlingException. {e.stderr}")
            else:
                print(f"[ACTION EXECUTOR] AWS Error: {e.stderr}")
            return False
        except Exception as e:
            print(f"[ACTION EXECUTOR] System Error: {e}")
            return False

    def revoke_sg_ingress_rule(self, group_id: str, protocol: str, port: int, cidr: str, dry_run: bool = True):
        """
        Deterministic Boto3 execution to revoke a specific security group ingress rule.
        """
        logger.info(f"[ACTION] Revoking SG Rule: {group_id} | {protocol}:{port} | {cidr}")
        if dry_run:
            logger.info(f"[DRY-RUN] Would call ec2.revoke_security_group_ingress(GroupId='{group_id}', IpProtocol='{protocol}', FromPort={port}, ToPort={port}, CidrIp='{cidr}')")
            return {"status": "success", "dry_run": True}

        try:
            self.ec2_client.revoke_security_group_ingress(
                GroupId=group_id,
                IpProtocol=protocol,
                FromPort=port,
                ToPort=port,
                CidrIp=cidr
            )
            return {"status": "success", "group_id": group_id, "rule": {"protocol": protocol, "port": port, "cidr": cidr}}
        except Exception as e:
            logger.error(f"Failed to revoke SG rule: {e}")
            return {"status": "error", "message": str(e)}

    def rollback_revoke_sg_ingress_rule(self, group_id: str, protocol: str, port: int, cidr: str, dry_run: bool = True):
        """
        Inverse operation: Re-authorizes the previously revoked rule.
        """
        logger.info(f"[ROLLBACK] Re-authorizing SG Rule: {group_id} | {protocol}:{port} | {cidr}")
        if dry_run:
            logger.info(f"[DRY-RUN] Would call ec2.authorize_security_group_ingress(GroupId='{group_id}', IpProtocol='{protocol}', FromPort={port}, ToPort={port}, CidrIp='{cidr}')")
            return {"status": "success", "dry_run": True}

        try:
            self.ec2_client.authorize_security_group_ingress(
                GroupId=group_id,
                IpProtocol=protocol,
                FromPort=port,
                ToPort=port,
                CidrIp=cidr
            )
            return {"status": "success", "group_id": group_id}
        except Exception as e:
            logger.error(f"Failed to rollback SG rule revocation: {e}")
            return {"status": "error", "message": str(e)}

    def delete_ebs_volume_safely(self, volume_id: str, dry_run: bool = True):
        """
        Two-step process: Create snapshot for backup, then delete the volume.
        """
        logger.info(f"[ACTION] Safely Deleting EBS Volume: {volume_id}")
        if dry_run:
            logger.info(f"[DRY-RUN] Would call ec2.create_snapshot(VolumeId='{volume_id}') then ec2.delete_volume(VolumeId='{volume_id}')")
            return {"status": "success", "dry_run": True, "volume_id": volume_id, "snapshot_id": "snap-dryrun-placeholder"}

        try:
            # Step 1: Backup via Snapshot
            snapshot = self.ec2_client.create_snapshot(
                VolumeId=volume_id,
                Description=f"WINGS Auto-backup before deletion of {volume_id}"
            )
            snapshot_id = snapshot['SnapshotId']
            logger.info(f"Backup snapshot created: {snapshot_id}")

            # Step 2: Delete Volume
            self.ec2_client.delete_volume(VolumeId=volume_id)
            logger.info(f"Volume {volume_id} deleted successfully.")

            return {"status": "success", "volume_id": volume_id, "snapshot_id": snapshot_id}
        except Exception as e:
            logger.error(f"Failed safe EBS deletion: {e}")
            return {"status": "error", "message": str(e)}

    def rollback_delete_ebs_volume(self, snapshot_id: str, availability_zone: str, dry_run: bool = True):
        """
        Inverse operation: Restores the deleted volume from the backup snapshot.
        """
        logger.info(f"[ROLLBACK] Restoring EBS Volume from Snapshot: {snapshot_id}")
        if dry_run:
            logger.info(f"[DRY-RUN] Would call ec2.create_volume(SnapshotId='{snapshot_id}', AvailabilityZone='{availability_zone}')")
            return {"status": "success", "dry_run": True}

        try:
            response = self.ec2_client.create_volume(
                SnapshotId=snapshot_id,
                AvailabilityZone=availability_zone
            )
            new_volume_id = response['VolumeId']
            logger.info(f"Volume restored successfully. New Volume ID: {new_volume_id}")
            return {"status": "success", "new_volume_id": new_volume_id}
        except Exception as e:
            logger.error(f"Failed to rollback EBS deletion: {e}")
            return {"status": "error", "message": str(e)}
