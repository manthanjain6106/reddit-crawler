"""Repository for chat history operations."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.database.connection import get_database
from app.database.models.chat_history_model import ChatHistory


class ChatRepository:
    """Repository for managing chat history."""
    
    COLLECTION_NAME = "chat_history"
    
    @staticmethod
    async def create_chat_history(
        session_id: str,
        messages: List[Dict[str, Any]],
        title: Optional[str] = None
    ) -> ChatHistory:
        """Create new chat history."""
        db = await get_database()
        collection = db[ChatRepository.COLLECTION_NAME]
        
        # Generate title from first user message if not provided
        if not title:
            title = ChatRepository.generate_title(messages)
        
        chat_history = ChatHistory(
            session_id=session_id,
            title=title,
            messages=messages,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        result = await collection.insert_one(chat_history.to_dict())
        doc = await collection.find_one({"_id": result.inserted_id})
        return ChatHistory.from_dict(doc)
    
    @staticmethod
    async def update_chat_history(
        session_id: str,
        messages: List[Dict[str, Any]]
    ) -> Optional[ChatHistory]:
        """Update chat history messages."""
        db = await get_database()
        collection = db[ChatRepository.COLLECTION_NAME]
        
        result = await collection.update_one(
            {"session_id": session_id},
            {
                "$set": {
                    "messages": messages,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        if result.matched_count > 0:
            doc = await collection.find_one({"session_id": session_id})
            return ChatHistory.from_dict(doc)
        return None
    
    @staticmethod
    async def get_chat_history(session_id: str) -> Optional[ChatHistory]:
        """Get chat history by session_id."""
        db = await get_database()
        collection = db[ChatRepository.COLLECTION_NAME]
        
        doc = await collection.find_one({"session_id": session_id})
        if doc:
            return ChatHistory.from_dict(doc)
        return None
    
    @staticmethod
    async def list_chat_histories(limit: int = 100, skip: int = 0) -> List[ChatHistory]:
        """List all chat histories (for sidebar)."""
        db = await get_database()
        collection = db[ChatRepository.COLLECTION_NAME]
        
        cursor = collection.find().sort("updated_at", -1).skip(skip).limit(limit)
        histories = []
        async for doc in cursor:
            histories.append(ChatHistory.from_dict(doc))
        return histories
    
    @staticmethod
    def generate_title(messages: List[Dict[str, Any]]) -> str:
        """Generate title from first user message."""
        for msg in messages:
            if msg.get("role") == "user":
                content = msg.get("content", "")
                # Truncate to 50 characters
                title = content[:50] + "..." if len(content) > 50 else content
                return title or "New Chat"
        return "New Chat"
    
    @staticmethod
    async def upsert_chat_history(
        session_id: str,
        messages: List[Dict[str, Any]],
        title: Optional[str] = None
    ) -> ChatHistory:
        """Create or update chat history."""
        existing = await ChatRepository.get_chat_history(session_id)
        
        if existing:
            # Update existing
            if not title:
                title = existing.title
            updated = await ChatRepository.update_chat_history(session_id, messages)
            if updated:
                return updated
        
        # Create new
        return await ChatRepository.create_chat_history(session_id, messages, title)





