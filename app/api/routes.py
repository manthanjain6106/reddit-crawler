from typing import List
from fastapi import APIRouter, HTTPException, status

from app.models.request import SearchWithCommentsRequest
from app.models.response import SearchWithCommentsResponse
from app.services.reddit_service import (
    run_search_with_comments_scraper,
    ApifyError,
)

router = APIRouter()


@router.post(
    "/reddit/search-with-comments",
    response_model=SearchWithCommentsResponse,
)
async def search_with_comments(payload: SearchWithCommentsRequest):
    """Search Reddit posts and return posts with nested comments.

    This endpoint searches Reddit posts using the provided `search` keyword,
    collects up to `postLimit` posts, then attaches up to `commentLimit`
    comments per post. Results are saved to MongoDB.
    """
    try:
        result = run_search_with_comments_scraper(payload)
        
        # Save crawl result to MongoDB
        try:
            from app.repositories.crawl_repository import CrawlRepository
            
            # Serialize posts for MongoDB storage
            posts_dict = [post.model_dump() for post in result.posts]
            
            # Prepare metadata
            metadata = {
                "postLimit": payload.postLimit,
                "commentLimit": payload.commentLimit,
                "sort": getattr(payload, "sort", None),
                "time": getattr(payload, "time", None)
            }
            
            # Save to MongoDB
            await CrawlRepository.save_crawl_result(
                search_query=payload.search or "",
                subreddits=payload.subreddits,
                posts=posts_dict,
                metadata=metadata
            )
        except Exception as e:
            # Log error but don't fail the request
            print(f"Warning: Failed to save crawl result to MongoDB: {e}")
        
    except ApifyError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))

    return result


@router.get("/reddit/crawls/{crawl_id}")
async def get_crawl_result(crawl_id: str):
    """Get saved crawl result by ID."""
    try:
        from app.repositories.crawl_repository import CrawlRepository
        
        crawl_result = await CrawlRepository.get_crawl_result(crawl_id)
        if not crawl_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crawl result not found: {crawl_id}"
            )
        
        return {
            "crawl_id": str(crawl_result._id),
            "search_query": crawl_result.search_query,
            "subreddits": crawl_result.subreddits,
            "posts": crawl_result.posts,
            "metadata": crawl_result.metadata,
            "created_at": crawl_result.created_at.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving crawl result: {str(e)}"
        )
