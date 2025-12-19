from typing import Any, Dict, List, Optional
from datetime import datetime

from apify_client import ApifyClient
from pydantic import ValidationError

from app.core.config import settings
from app.models.request import SearchWithCommentsRequest
from app.models.response import CommentResponse, PostResponse, SearchWithCommentsResponse


class ApifyError(RuntimeError):
    pass


def _extract_post_id(raw: Any) -> Optional[str]:
    if not raw:
        return None
    if isinstance(raw, str):
        v = raw
    elif isinstance(raw, dict):
        v = raw.get("id") or raw.get("postId") or raw.get("post_id")
    else:
        v = None
    if not v:
        return None
    # strip common prefixes like 't3_'
    return str(v).replace("t3_", "").replace("t3/", "")


def _is_post_item(item: Dict[str, Any]) -> bool:
    if not isinstance(item, dict):
        return False
    
    # Check 'kind' field (Reddit API style: t3=Link/Post, or simple 'post')
    k = item.get("kind")
    if isinstance(k, str) and k in ("t3", "Link", "post"):
        return True

    t = item.get("type")
    if isinstance(t, str) and t.lower() == "post":
        return True
    
    # Check nested data if present
    data = item.get("data")
    if isinstance(data, dict):
        if data.get("title"):
             return True

    # posts typically have title
    if item.get("title"):
        return True
    return False


def _is_comment_item(item: Dict[str, Any]) -> bool:
    if not isinstance(item, dict):
        return False
        
    # Check 'kind' field (Reddit API style: t1=Comment, or simple 'comment')
    k = item.get("kind")
    if isinstance(k, str) and k in ("t1", "Comment", "comment"):
        return True

    t = item.get("type")
    if isinstance(t, str) and t.lower() == "comment":
        return True
    
    # Check nested data
    data = item.get("data")
    if isinstance(data, dict):
        if "body" in data or "text" in data:
            return True

    if "comment" in item and isinstance(item.get("comment"), dict):
        return True
    if ("body" in item or "commentText" in item or "text" in item) and not item.get("title"):
        return True
    return False


def _normalize_comment(item: Dict[str, Any]) -> Optional[CommentResponse]:
    # attempt multiple shapes
    # If wrapped in "data", use that
    if isinstance(item.get("data"), dict):
        comment_obj = item["data"]
    elif isinstance(item.get("comment"), dict):
        comment_obj = item["comment"]
    else:
        comment_obj = item

    comment_id = (
        comment_obj.get("id")
        or item.get("commentId")
        or item.get("id")
    )
    if not comment_id:
        return None

    text = (
        comment_obj.get("text")
        or comment_obj.get("body")
        or item.get("body")
        or item.get("commentText")
        or item.get("text")
        or ""
    )

    author = comment_obj.get("author") or item.get("author") or item.get("username")

    score = comment_obj.get("score") or item.get("score") or item.get("ups")

    created_raw = (
        comment_obj.get("createdAt")
        or comment_obj.get("created_utc")
        or item.get("createdAt")
        or item.get("created_at")
    )
    created_at = None
    if created_raw:
        try:
            if isinstance(created_raw, (int, float)):
                created_at = datetime.fromtimestamp(int(created_raw))
            else:
                created_at = datetime.fromisoformat(str(created_raw))
        except Exception:
            created_at = None

    try:
        return CommentResponse(
            commentId=str(comment_id),
            commentText=str(text or ""),
            author=author,
            score=(int(score) if score is not None else None),
            createdAt=created_at,
        )
    except ValidationError:
        return None


def _normalize_post(item: Dict[str, Any]) -> Optional[PostResponse]:
    # If wrapped in "data", use that
    post_obj = item.get("data") if isinstance(item.get("data"), dict) else item
    post_id = (
        post_obj.get("id")
        or post_obj.get("postId")
        or post_obj.get("post_id")
    )
    if not post_id:
        return None

    title = post_obj.get("title") or ""
    text = post_obj.get("selftext") or post_obj.get("text") or post_obj.get("body")
    author = post_obj.get("author") or post_obj.get("username")
    score = post_obj.get("score") or post_obj.get("ups")
    subreddit = post_obj.get("subreddit")
    post_url = post_obj.get("url") or post_obj.get("postUrl")

    created_raw = post_obj.get("createdAt") or post_obj.get("created_utc") or post_obj.get("created_at")
    created_at = None
    if created_raw:
        try:
            if isinstance(created_raw, (int, float)):
                created_at = datetime.fromtimestamp(int(created_raw))
            else:
                created_at = datetime.fromisoformat(str(created_raw))
        except Exception:
            created_at = None

    try:
        return PostResponse(
            postId=str(post_id),
            title=str(title),
            text=(str(text) if text is not None else None),
            author=author,
            score=(int(score) if score is not None else None),
            subreddit=subreddit,
            postUrl=post_url,
            createdAt=created_at,
            comments=[],
        )
    except ValidationError:
        return None


def run_search_with_comments_scraper(payload: SearchWithCommentsRequest) -> SearchWithCommentsResponse:
    client = ApifyClient(settings.APIFY_TOKEN)

    # Base input options
    actor_input: Dict[str, Any] = {
        "scrapeComments": True,
        "maxComments": payload.commentLimit,
        "maxItems": payload.postLimit,
        "maxPosts": max(10, payload.postLimit),
        "maxRequestsPerCrawl": 20,
    }

    print(f"DEBUG: payload={payload}")

    # Prepare search query and subreddits
    query = payload.search.strip() if payload.search else ""
    
    valid_subreddits: List[str] = []
    if getattr(payload, "subreddits", None):
        valid = [s.strip() for s in payload.subreddits if isinstance(s, str) and s.strip()]
        # remove r/ prefix if present (though model validator handles this, good to be safe)
        valid_subreddits = [s.lstrip("r/").lstrip("/") for s in valid]

    if not valid_subreddits:
        raise ApifyError(
            "reddit-scraper-search-fast requires at least one subreddit"
        )

    if query:
        # --- SCENARIO A: Search Mode ---
        # The actor documentation and error suggest "Search Queries" or "searches" is required.
        # "searches" is the standard key for many Apify reddit scrapers.
        actor_input["queries"] = [query]
        actor_input["subreddits"] = valid_subreddits
        # Removing subredditKeywords as it might be redundant or conflicting if 'searches' works.
        # If this fails, we can add it back with the specific "subreddit:query" format.
    
    else:
        # --- SCENARIO B: Feed Mode (No Search) ---
        # Use startUrls to scrape the subreddit feed directly.
        # "You must provide ... or Reddit URLs as input."
        urls = []
        for sub in valid_subreddits:
            base_url = f"https://www.reddit.com/r/{sub}"
            if payload.sort == "new":
                url = f"{base_url}/new/"
            elif payload.sort == "top":
                url = f"{base_url}/top/?t={payload.time}"
            else:
                url = base_url # default
            
            urls.append({"url": url})
        
        actor_input["startUrls"] = urls

    print(f"DEBUG: actor_input={actor_input}")

    try:
        run = client.actor(settings.APIFY_ACTOR).call(run_input=actor_input)
    except Exception as exc:  # pragma: no cover - external error handling
        raise ApifyError(f"Failed to start or call Apify actor: {exc}")

    # find dataset id
    dataset_id = None
    for key in ("defaultDatasetId", "defaultDataset", "datasetId"):
        val = run.get(key)
        if val:
            # val may be an id string or an object
            if isinstance(val, str):
                dataset_id = val
            elif isinstance(val, dict):
                dataset_id = val.get("id")
            if dataset_id:
                break

    if not dataset_id:
        default_dataset = run.get("defaultDataset")
        if isinstance(default_dataset, dict):
            dataset_id = default_dataset.get("id")

    if not dataset_id:
        raise ApifyError("Apify run did not return a default dataset id")

    print(f"DEBUG: Dataset ID: {dataset_id}")

    try:
        items_resp = client.dataset(dataset_id).list_items()
        
        # Handle both dict (raw) and ListPage (object) responses
        if isinstance(items_resp, dict):
            raw_items = items_resp.get("items", [])
        elif hasattr(items_resp, "items"):
            raw_items = getattr(items_resp, "items", [])
        else:
            raw_items = []
            
    except Exception as exc:  # pragma: no cover - external error handling
        raise ApifyError(f"Failed to fetch dataset items: {exc}")



    # Debug: Print distribution of item kinds
    kinds = {}
    for item in raw_items:
        k = item.get("kind") or item.get("type") or "unknown"
        kinds[str(k)] = kinds.get(str(k), 0) + 1
    print(f"DEBUG: Item kinds distribution: {kinds}")

    # First pass: collect posts up to postLimit
    posts_map: Dict[str, PostResponse] = {}
    for item in raw_items:
        if _is_post_item(item):
            post = _normalize_post(item)
            if post and post.postId not in posts_map:
                posts_map[post.postId] = post
            if len(posts_map) >= payload.postLimit:
                break

    # Second pass: collect comments and assign to posts
    comment_count = 0
    for item in raw_items:
        if not _is_comment_item(item):
            continue
        
        comment_count += 1
        # find post id for comment
        # comments may have link_id like 't3_abc123'
        link = item.get("link_id") or item.get("postId") or item.get("post_id") or item.get("link")
        post_id = _extract_post_id(link) or _extract_post_id(item.get("postId"))
        
        if comment_count <= 2:
            print(f"DEBUG: Found comment keys: {list(item.keys())}")
            print(f"DEBUG: Extracted post_id for comment: {post_id} (link_id={item.get('link_id')}, postId={item.get('postId')})")

        if not post_id:
            # try nested comment object
            comment_obj = item.get("comment") if isinstance(item.get("comment"), dict) else None
            if comment_obj:
                post_id = _extract_post_id(comment_obj.get("link_id") or comment_obj.get("postId"))
        if not post_id:
            continue
        if post_id not in posts_map:
            continue
        comment = _normalize_comment(item)
        if not comment:
            continue
        post = posts_map[post_id]
        if len(post.comments) < payload.commentLimit:
            post.comments.append(comment)

    posts_list = list(posts_map.values())

    result = SearchWithCommentsResponse(totalPosts=len(posts_list), posts=posts_list)
    
    # Note: Crawl results are saved to MongoDB in the chat_routes handler
    # after the LangGraph agent completes, to avoid async/sync issues
    
    return result


