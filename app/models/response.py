from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Optional


class CommentResponse(BaseModel):
    commentId: str = Field(...)
    commentText: str = Field(...)
    author: Optional[str] = None
    score: Optional[int] = None
    createdAt: Optional[datetime] = None


class PostResponse(BaseModel):
    postId: str = Field(...)
    title: str = Field(...)
    text: Optional[str] = None
    author: Optional[str] = None
    score: Optional[int] = None
    subreddit: Optional[str] = None
    postUrl: Optional[str] = None
    createdAt: Optional[datetime] = None
    comments: List[CommentResponse] = Field(default_factory=list)


class SearchWithCommentsResponse(BaseModel):
    totalPosts: int = Field(...)
    posts: List[PostResponse] = Field(default_factory=list)
    model_config = {
        "from_attributes": True,
    }
