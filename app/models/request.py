from typing import List, Literal
from pydantic import BaseModel, Field, model_validator


class SearchWithCommentsRequest(BaseModel):
    """Request payload for searching posts and returning nested comments.

    - `search`: required search keyword
    - `subreddits`: list of subreddit names (default: ["all"]) without r/
    - `postLimit`: maximum number of posts to return (default 10)
    - `commentLimit`: maximum comments per post (default 50)
    - `sort`: how threads should be sorted when searching
    - `time`: time window for `top` sorting
    """

    search: str = Field(..., min_length=1)
    subreddits: List[str] = Field(default_factory=lambda: ["all"], min_items=1)
    postLimit: int = Field(10, ge=1, le=1000)
    commentLimit: int = Field(50, ge=1, le=5000)
    sort: Literal["new", "top"] = Field("new")
    time: Literal["day", "week", "month", "year", "all"] = Field("week")

    @model_validator(mode="after")
    def normalize_subreddits(self):
        subs = self.subreddits
        if subs:
            self.subreddits = [s.strip().lstrip("/r/").lstrip("r/") for s in subs]
        return self
