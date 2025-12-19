"""ChatHistory document model for MongoDB."""
from datetime import datetime
from typing import List, Dict, Any, Optional
from bson import ObjectId


class ChatHistory:
    """Chat history document structure."""
    
    def __init__(
        self,
        session_id: str,
        title: str,
        messages: List[Dict[str, Any]],
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        _id: Optional[ObjectId] = None
    ):
        self._id = _id
        self.session_id = session_id
        self.title = title
        self.messages = messages
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB storage."""
        doc = {
            "session_id": self.session_id,
            "title": self.title,
            "messages": self.messages,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
        if self._id:
            doc["_id"] = self._id
        return doc
    
    @classmethod
    def from_dict(cls, doc: Dict[str, Any]) -> "ChatHistory":
        """Create from MongoDB document."""
        return cls(
            _id=doc.get("_id"),
            session_id=doc["session_id"],
            title=doc["title"],
            messages=doc["messages"],
            created_at=doc.get("created_at"),
            updated_at=doc.get("updated_at")
        )





