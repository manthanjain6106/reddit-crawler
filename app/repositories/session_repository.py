"""Repository for user session operations."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.database.connection import get_database
from app.database.models.session_model import UserSession


class SessionRepository:
    """Repository for managing user sessions."""
    
    COLLECTION_NAME = "user_sessions"
    
    @staticmethod
    async def get_session(session_id: str) -> Optional[UserSession]:
        """Get session by session_id."""
        db = await get_database()
        collection = db[SessionRepository.COLLECTION_NAME]
        
        doc = await collection.find_one({"session_id": session_id})
        if doc:
            return UserSession.from_dict(doc)
        return None
    
    @staticmethod
    async def save_session(session_id: str, state_dict: Dict[str, Any]) -> UserSession:
        """Save or update session."""
        db = await get_database()
        collection = db[SessionRepository.COLLECTION_NAME]
        
        # Check if session exists
        existing = await collection.find_one({"session_id": session_id})
        
        if existing:
            # Update existing session
            await collection.update_one(
                {"session_id": session_id},
                {
                    "$set": {
                        "state": state_dict,
                        "last_accessed": datetime.utcnow()
                    }
                }
            )
            doc = await collection.find_one({"session_id": session_id})
            return UserSession.from_dict(doc)
        else:
            # Create new session
            session = UserSession(
                session_id=session_id,
                state=state_dict,
                created_at=datetime.utcnow(),
                last_accessed=datetime.utcnow()
            )
            result = await collection.insert_one(session.to_dict())
            doc = await collection.find_one({"_id": result.inserted_id})
            return UserSession.from_dict(doc)
    
    @staticmethod
    async def delete_session(session_id: str) -> bool:
        """Delete session by session_id."""
        db = await get_database()
        collection = db[SessionRepository.COLLECTION_NAME]
        
        result = await collection.delete_one({"session_id": session_id})
        return result.deleted_count > 0
    
    @staticmethod
    async def list_sessions(limit: int = 100, skip: int = 0) -> List[UserSession]:
        """List all sessions (admin function)."""
        db = await get_database()
        collection = db[SessionRepository.COLLECTION_NAME]
        
        cursor = collection.find().sort("last_accessed", -1).skip(skip).limit(limit)
        sessions = []
        async for doc in cursor:
            sessions.append(UserSession.from_dict(doc))
        return sessions





