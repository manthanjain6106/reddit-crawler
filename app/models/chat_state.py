from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from app.models.response import SearchWithCommentsResponse

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatAgentState(BaseModel):
    messages: List[ChatMessage] = Field(default_factory=list)
    questions_asked: int = Field(default=0)
    user_answers: Dict[str, Any] = Field(default_factory=dict)
    ready_to_crawl: bool = Field(default=False)
    crawl_result: Optional[SearchWithCommentsResponse] = None
    analysis: Optional[str] = None
    
    # Internal scratchpad for the agent (optional but good for debugging)
    scratchpad: Dict[str, Any] = Field(default_factory=dict)
