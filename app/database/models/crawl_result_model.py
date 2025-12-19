"""CrawlResult document model for MongoDB."""
from datetime import datetime
from typing import List, Dict, Any, Optional
from bson import ObjectId


class CrawlResult:
    """Crawl result document structure."""
    
    def __init__(
        self,
        search_query: str,
        subreddits: List[str],
        posts: List[Dict[str, Any]],
        metadata: Dict[str, Any],
        created_at: Optional[datetime] = None,
        _id: Optional[ObjectId] = None
    ):
        self._id = _id
        self.search_query = search_query
        self.subreddits = subreddits
        self.posts = posts
        self.metadata = metadata
        self.created_at = created_at or datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB storage."""
        doc = {
            "search_query": self.search_query,
            "subreddits": self.subreddits,
            "posts": self.posts,
            "metadata": self.metadata,
            "created_at": self.created_at
        }
        if self._id:
            doc["_id"] = self._id
        return doc
    
    @classmethod
    def from_dict(cls, doc: Dict[str, Any]) -> "CrawlResult":
        """Create from MongoDB document."""
        return cls(
            _id=doc.get("_id"),
            search_query=doc["search_query"],
            subreddits=doc["subreddits"],
            posts=doc["posts"],
            metadata=doc["metadata"],
            created_at=doc.get("created_at")
        )





