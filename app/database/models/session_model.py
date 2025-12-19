"""UserSession document model for MongoDB."""
from datetime import datetime
from typing import Dict, Any, Optional
from bson import ObjectId


class UserSession:
    """User session document structure."""
    
    def __init__(
        self,
        session_id: str,
        state: Dict[str, Any],
        created_at: Optional[datetime] = None,
        last_accessed: Optional[datetime] = None,
        _id: Optional[ObjectId] = None
    ):
        self._id = _id
        self.session_id = session_id
        self.state = state
        self.created_at = created_at or datetime.utcnow()
        self.last_accessed = last_accessed or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB storage."""
        doc = {
            "session_id": self.session_id,
            "state": self.state,
            "created_at": self.created_at,
            "last_accessed": self.last_accessed
        }
        if self._id:
            doc["_id"] = self._id
        return doc
    
    @classmethod
    def from_dict(cls, doc: Dict[str, Any]) -> "UserSession":
        """Create from MongoDB document."""
        return cls(
            _id=doc.get("_id"),
            session_id=doc["session_id"],
            state=doc["state"],
            created_at=doc.get("created_at"),
            last_accessed=doc.get("last_accessed")
        )





