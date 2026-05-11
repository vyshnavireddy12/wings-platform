import os
import logging
import json
import asyncio
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

MEMORY_FILE = ".wings_memory.json"

class DatabaseManager:
    """
    Manages the async MongoDB connection using Motor.
    Fails gracefully to FileSystem persistence if MongoDB is unavailable.
    """
    def __init__(self):
        self.client = None
        self.db = None
        self.is_mongo = False
        
        try:
            from motor.motor_asyncio import AsyncIOMotorClient
            uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
            self.client = AsyncIOMotorClient(uri, serverSelectionTimeoutMS=1000)
            self.db = self.client.wings_governance
            self.is_mongo = True
            logger.info("[DB] Async MongoDB Client Initialized.")
        except Exception:
            logger.warning("[DB] MongoDB unavailable. Falling back to FileSystem Persistence (.wings_memory.json)")

    @property
    def audit_logs(self):
        if self.is_mongo: return self.db.audit_logs
        return FileCollection("audit_logs")
        
    @property
    def decision_memory(self):
        if self.is_mongo: return self.db.decision_memory
        return FileCollection("decision_memory")

class FileCollection:
    """
    Simulates a MongoDB collection using a local JSON file.
    """
    def __init__(self, name: str):
        self.name = name
        if not os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, 'w') as f:
                json.dump({}, f)

    def _read_all(self) -> Dict[str, List[Any]]:
        try:
            with open(MEMORY_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            return {}

    def _write_all(self, data: Dict[str, List[Any]]):
        with open(MEMORY_FILE, 'w') as f:
            json.dump(data, f, indent=2)

    async def insert_one(self, document: Dict[str, Any]):
        data = self._read_all()
        if self.name not in data:
            data[self.name] = []
        data[self.name].append(document)
        self._write_all(data)
        return True
        
    async def find_one(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = self._read_all()
        collection = data.get(self.name, [])
        for doc in collection:
            # Simple match for equality
            if all(doc.get(k) == v for k, v in query.items()):
                return doc
        return None

    async def find(self, query: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        data = self._read_all()
        collection = data.get(self.name, [])
        if not query:
            return collection
        return [doc for doc in collection if all(doc.get(k) == v for k, v in query.items())]

# Singleton instance
db = DatabaseManager()
