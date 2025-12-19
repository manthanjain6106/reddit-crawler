"""Chat API routes with session management."""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from app.core.session import generate_session_id, load_session, save_session
from app.services.langgraph_agent import app_graph
from app.models.chat_state import ChatMessage
from app.repositories.chat_repository import ChatRepository


router = APIRouter()


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    session_id: Optional[str] = None
    message: str


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    session_id: str
    assistant: str


class ChatHistoryItem(BaseModel):
    """Chat history item for listing."""
    session_id: str
    title: str
    created_at: str
    updated_at: str


class ChatHistoryResponse(BaseModel):
    """Full chat history response."""
    session_id: str
    title: str
    messages: List[dict]
    created_at: str
    updated_at: str


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest):
    """
    Main chat endpoint with session management.
    
    - If session_id is provided, loads existing state
    - If session_id is missing, generates new one
    - Runs LangGraph agent and saves state to MongoDB
    """
    try:
        # 1. Generate or use provided session_id
        session_id = payload.session_id or generate_session_id()
        
        # 2. Load state from MongoDB (or create new)
        state = await load_session(session_id)
        
        # 3. Add user message to state
        user_msg = ChatMessage(role="user", content=payload.message)
        state.messages.append(user_msg)
        
        # 4. Run LangGraph agent
        final_state_dict = app_graph.invoke(state)
        
        # Convert dict back to ChatAgentState if needed
        if isinstance(final_state_dict, dict):
            # Handle messages conversion
            if "messages" in final_state_dict:
                messages = []
                for msg_dict in final_state_dict["messages"]:
                    if isinstance(msg_dict, dict):
                        messages.append(ChatMessage(**msg_dict))
                    else:
                        messages.append(msg_dict)
                final_state_dict["messages"] = messages
            
            # Handle crawl_result if present
            if "crawl_result" in final_state_dict and final_state_dict["crawl_result"]:
                from app.models.response import SearchWithCommentsResponse
                if isinstance(final_state_dict["crawl_result"], dict):
                    final_state_dict["crawl_result"] = SearchWithCommentsResponse(**final_state_dict["crawl_result"])
            
            final_state = type(state)(**final_state_dict)
        else:
            final_state = final_state_dict
        
        # 5. Save updated state to MongoDB
        await save_session(session_id, final_state)
        
        # 6. Save crawl result to MongoDB if present
        if final_state.crawl_result:
            try:
                from app.repositories.crawl_repository import CrawlRepository
                from app.models.request import SearchWithCommentsRequest
                
                # Extract search parameters from user_answers
                user_answers = final_state.user_answers
                search_query = user_answers.get("search_query", "")
                subreddits = user_answers.get("subreddits", ["all"])
                if isinstance(subreddits, str):
                    subreddits = [subreddits]
                
                # Serialize posts for MongoDB storage
                posts_dict = [post.model_dump() for post in final_state.crawl_result.posts]
                
                # Prepare metadata
                metadata = {
                    "postLimit": user_answers.get("post_limit", 5),
                    "commentLimit": 5,
                    "sort": user_answers.get("sort_by", "top"),
                    "time": user_answers.get("time_filter", "week")
                }
                
                # Save to MongoDB
                await CrawlRepository.save_crawl_result(
                    search_query=search_query,
                    subreddits=subreddits,
                    posts=posts_dict,
                    metadata=metadata
                )
            except Exception as e:
                # Log error but don't fail the request
                print(f"Warning: Failed to save crawl result to MongoDB: {e}")
        
        # 7. Save chat history to MongoDB
        messages_dict = [msg.model_dump() for msg in final_state.messages]
        await ChatRepository.upsert_chat_history(session_id, messages_dict)
        
        # 7. Extract latest assistant response
        assistant_message = ""
        if final_state.messages:
            # Find last assistant message
            for msg in reversed(final_state.messages):
                if msg.role == "assistant":
                    assistant_message = msg.content
                    break
        
        return ChatResponse(session_id=session_id, assistant=assistant_message)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat request: {str(e)}"
        )


@router.get("/chat/history", response_model=List[ChatHistoryItem])
async def list_chat_history(limit: int = 100, skip: int = 0):
    """List all chat histories (for sidebar)."""
    try:
        histories = await ChatRepository.list_chat_histories(limit=limit, skip=skip)
        return [
            ChatHistoryItem(
                session_id=h.session_id,
                title=h.title,
                created_at=h.created_at.isoformat(),
                updated_at=h.updated_at.isoformat()
            )
            for h in histories
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing chat history: {str(e)}"
        )


@router.get("/chat/history/{session_id}", response_model=ChatHistoryResponse)
async def get_chat_history(session_id: str):
    """Get full chat history for a session."""
    try:
        history = await ChatRepository.get_chat_history(session_id)
        if not history:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat history not found for session: {session_id}"
            )
        
        return ChatHistoryResponse(
            session_id=history.session_id,
            title=history.title,
            messages=history.messages,
            created_at=history.created_at.isoformat(),
            updated_at=history.updated_at.isoformat()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving chat history: {str(e)}"
        )


@router.get("/sessions/{session_id}")
async def get_session_state(session_id: str):
    """Get raw LangGraph state for debugging/admin."""
    try:
        state = await load_session(session_id)
        return state.model_dump()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving session state: {str(e)}"
        )
