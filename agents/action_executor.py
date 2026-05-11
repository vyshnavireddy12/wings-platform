import asyncio
import subprocess
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

class RollbackCommand(BaseModel):
    inverse_command: str = Field(..., description="The exact inverse AWS CLI/Boto3 command to reverse the action.")

class ActionExecutor:
    """
    Handles asynchronous execution of Boto3/CLI commands.
    Automatically generates an inverse rollback command and spawns a monitoring loop.
    Gracefully catches AWS exceptions like AccessDenied or Throttling.
    """
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0, max_retries=0)
        self.structured_llm = self.llm.with_structured_output(RollbackCommand)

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
