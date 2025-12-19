"""Session management service for loading and saving LangGraph state."""
import uuid
from typing import Optional
from app.models.chat_state import ChatAgentState, ChatMessage
from app.repositories.session_repository import SessionRepository


def generate_session_id() -> str:
    """Generate a unique session ID."""
    return str(uuid.uuid4())


async def load_session(session_id: str) -> ChatAgentState:
    """Load session state from MongoDB."""
    session_doc = await SessionRepository.get_session(session_id)
    
    if session_doc:
        # Deserialize state dict to ChatAgentState
        state_dict = session_doc.state.copy()
        
        # Convert messages list to ChatMessage objects
        messages = []
        if "messages" in state_dict and state_dict["messages"]:
            for msg_dict in state_dict["messages"]:
                if isinstance(msg_dict, dict):
                    messages.append(ChatMessage(**msg_dict))
                elif isinstance(msg_dict, ChatMessage):
                    messages.append(msg_dict)
            state_dict["messages"] = messages
        
        # Handle crawl_result if present (it's a Pydantic model)
        if "crawl_result" in state_dict and state_dict["crawl_result"]:
            # Import here to avoid circular imports
            from app.models.response import SearchWithCommentsResponse
            if isinstance(state_dict["crawl_result"], dict):
                state_dict["crawl_result"] = SearchWithCommentsResponse(**state_dict["crawl_result"])
            # If it's already a SearchWithCommentsResponse, keep it
        
        return ChatAgentState(**state_dict)
    
    # Return new session if not found
    return create_new_session()


def create_new_session() -> ChatAgentState:
    """Create a new session with default state."""
    return ChatAgentState(
        messages=[],
        questions_asked=0,
        user_answers={},
        ready_to_crawl=False,
        crawl_result=None,
        analysis=None
    )


async def save_session(session_id: str, state: ChatAgentState) -> None:
    """Save session state to MongoDB."""
    # Serialize ChatAgentState to dict
    state_dict = state.model_dump()
    
    # Handle Pydantic models in state (like crawl_result)
    # model_dump() already converts Pydantic models to dict, but ensure it's JSON-serializable
    if state_dict.get("crawl_result"):
        # If it's still a Pydantic model, convert to dict
        from app.models.response import SearchWithCommentsResponse
        if isinstance(state.crawl_result, SearchWithCommentsResponse):
            state_dict["crawl_result"] = state.crawl_result.model_dump()
    
    # Save to MongoDB
    await SessionRepository.save_session(session_id, state_dict)

