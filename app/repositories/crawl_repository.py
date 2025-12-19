"""Repository for crawl result operations."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from bson import ObjectId
from app.database.connection import get_database
from app.database.models.crawl_result_model import CrawlResult


class CrawlRepository:
    """Repository for managing crawl results."""
    
    COLLECTION_NAME = "crawl_results"
    
    @staticmethod
    async def save_crawl_result(
        search_query: str,
        subreddits: List[str],
        posts: List[Dict[str, Any]],
        metadata: Dict[str, Any]
    ) -> CrawlResult:
        """Save crawl result to MongoDB."""
        db = await get_database()
        collection = db[CrawlRepository.COLLECTION_NAME]
        
        crawl_result = CrawlResult(
            search_query=search_query,
            subreddits=subreddits,
            posts=posts,
            metadata=metadata,
            created_at=datetime.utcnow()
        )
        
        result = await collection.insert_one(crawl_result.to_dict())
        doc = await collection.find_one({"_id": result.inserted_id})
        return CrawlResult.from_dict(doc)
    
    @staticmethod
    async def get_crawl_result(crawl_id: str) -> Optional[CrawlResult]:
        """Get crawl result by ID."""
        db = await get_database()
        collection = db[CrawlRepository.COLLECTION_NAME]
        
        try:
            object_id = ObjectId(crawl_id)
            doc = await collection.find_one({"_id": object_id})
            if doc:
                return CrawlResult.from_dict(doc)
        except Exception:
            pass
        return None
    
    @staticmethod
    async def list_crawl_results(limit: int = 100, skip: int = 0) -> List[CrawlResult]:
        """List all crawl results."""
        db = await get_database()
        collection = db[CrawlRepository.COLLECTION_NAME]
        
        cursor = collection.find().sort("created_at", -1).skip(skip).limit(limit)
        results = []
        async for doc in cursor:
            results.append(CrawlResult.from_dict(doc))
        return results





