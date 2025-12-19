# Reddit Post + Comment Crawler

Small FastAPI microservice that searches Reddit posts using the Apify `apify/reddit-scraper` actor and returns posts with their nested comments.

Key behavior
- The service searches Reddit POSTS by keyword and returns posts with nested COMMENT lists.
- Orphan comments (comments without a matched post in the result set) are discarded.

Quick start

1. Copy `.env.example` to `.env` and set `APIFY_TOKEN`.
2. Install dependencies and run with `uvicorn`.

```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Environment
- `APIFY_TOKEN` (required): Apify API token.
- `APIFY_ACTOR` (optional): Actor id, defaults to `apify/reddit-scraper`.

Endpoint

POST /reddit/search-with-comments

Request JSON (example):

```json
{
  "search": "manthan",
  "subreddits": ["all"],
  "postLimit": 10,
  "commentLimit": 50,
  "sort": "new",
  "time": "week"
}
```

Notes
- `postLimit` controls how many POST objects are returned. The service first collects up to `postLimit` posts from the Apify dataset, then attaches up to `commentLimit` comments per post.
- Response objects are normalized using Pydantic models. Returned fields per post: `postId`, `title`, `text`, `author`, `score`, `subreddit`, `postUrl`, `createdAt`, and `comments` (array of comment objects). Comment fields: `commentId`, `commentText`, `author`, `score`, `createdAt`.
- Errors from Apify are translated into HTTP 502 responses.

Security
- Do not commit your `.env` with `APIFY_TOKEN` to source control.

Example curl

```bash
curl -X POST http://localhost:8000/reddit/search-with-comments \
  -H "Content-Type: application/json" \
  -d '{"search":"manthan","postLimit":5}'
```
