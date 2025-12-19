---
name: Production-Ready Conversational AI Microservice
overview: Build a production-ready conversational AI microservice with MongoDB persistence, LangGraph agent flow, and Next.js integration. Implements stateless HTTP API with stateful MongoDB-backed sessions.
todos:
  - id: setup-database-layer
    content: Create MongoDB connection manager and document models for sessions, chat history, and crawl results
    status: completed
  - id: create-session-service
    content: Create core/session.py for session management (generate, load, save session state)
    status: completed
    dependencies:
      - setup-database-layer
  - id: create-repositories
    content: Create repository layer with CRUD operations for sessions, chat history, and crawl results
    status: completed
    dependencies:
      - setup-database-layer
  - id: update-config
    content: Add MongoDB configuration settings (MONGODB_URI, MONGODB_DB_NAME) to config.py
    status: completed
  - id: refactor-chat-routes
    content: Refactor chat_routes.py to use session_id, load/save state from MongoDB, and return Next.js-compatible responses
    status: completed
    dependencies:
      - create-session-service
      - create-repositories
  - id: integrate-crawl-storage
    content: Update reddit_service.py to save crawl results to MongoDB after scraping
    status: completed
    dependencies:
      - create-repositories
  - id: integrate-chat-storage
    content: Update langgraph_agent.py to save chat history to MongoDB after conversations
    status: completed
    dependencies:
      - create-repositories
  - id: add-history-endpoints
    content: Add GET /chat/history and GET /chat/history/{session_id} endpoints
    status: completed
    dependencies:
      - create-repositories
  - id: add-session-endpoint
    content: Add GET /sessions/{session_id} endpoint for debugging/admin access
    status: completed
    dependencies:
      - create-session-service
  - id: setup-cors
    content: Configure CORS middleware in main.py for Next.js (localhost:3000)
    status: completed
  - id: update-dependencies
    content: Add motor and pymongo to requirements.txt
    status: completed
  - id: verify-langgraph-flow
    content: Verify LangGraph agent asks minimum 3 questions before crawling
    status: completed
---

# Production-Ready Conversational AI Microservice Plan

## Architecture Overview

```mermaid
flowchart TD
    NextJS[Next.js Frontend<br/>localhost:3000] -->|POST /chat<br/>session_id + message| FastAPI[FastAPI Microservice<br/>Port 8000]
    FastAPI -->|Load State| SessionService[Session Service]
    SessionService -->|Query| MongoDB[(MongoDB)]
    FastAPI -->|Execute| LangGraph[LangGraph Agent]
    LangGraph -->|Ask Questions| Gemini[Google Gemini<br/>gemini-1.5-pro]
    LangGraph -->|Crawl| RedditService[Reddit Crawler]
    RedditService -->|Save| MongoDB
    LangGraph -->|Save State| SessionService
    SessionService -->|Save| MongoDB
    FastAPI -->|Return Response| NextJS
```

## Core Flow

```
User → Next.js Chat UI → FastAPI → Load Session from MongoDB → 
LangGraph Agent → Ask Questions (min 3) → Crawl Reddit → 
Analyze → Save to MongoDB → Return Response
```

## Implementation Plan

### 1. Database Layer (`app/database/`)

#### `connection.py`
- Async MongoDB client using `motor`
- Connection pooling
- Database initialization
- Health check method

#### `models/` (MongoDB Document Models)
- **`__init__.py`**: Export all models
- **`session_model.py`**: UserSession document schema
- **`chat_history_model.py`**: ChatHistory document schema  
- **`crawl_result_model.py`**: CrawlResult document schema

### 2. Core Session Management (`app/core/session.py`)

**CRITICAL**: This is the heart of session persistence.

- `generate_session_id()`: Generate unique session ID (UUID)
- `load_session(session_id)`: Load ChatAgentState from MongoDB
- `save_session(session_id, state)`: Save ChatAgentState to MongoDB
- `create_new_session()`: Initialize new session with default state

**Session Flow**:
1. Request arrives with optional `session_id`
2. If missing → generate new `session_id`
3. Load state from MongoDB (or create new)
4. Run LangGraph with loaded state
5. Save updated state back to MongoDB
6. Return response with `session_id`

### 3. Repository Layer (`app/repositories/`)

#### `session_repository.py`
- `get_session(session_id)`: Get session document
- `save_session(session_id, state_dict)`: Save/update session
- `delete_session(session_id)`: Delete session
- `list_sessions(limit, skip)`: List all sessions (admin)

#### `chat_repository.py`
- `create_chat_history(session_id, messages, title)`: Create chat history
- `update_chat_history(session_id, messages)`: Update messages
- `get_chat_history(session_id)`: Get full chat history
- `list_chat_histories(limit, skip)`: List all chats (for sidebar)
- `generate_title(messages)`: Auto-generate title from first user message

#### `crawl_repository.py`
- `save_crawl_result(search_query, subreddits, posts, metadata)`: Save crawl
- `get_crawl_result(crawl_id)`: Get specific crawl
- `list_crawl_results(limit, skip)`: List all crawls

### 4. Service Layer Updates

#### `app/services/langgraph_agent.py`
- **NO CHANGES** to LangGraph flow (already asks 3 questions)
- Add callback to save chat history after conversation completes
- Ensure state is properly serializable for MongoDB

#### `app/services/reddit_service.py`
- After successful crawl, save result to MongoDB via `crawl_repository`
- Return crawl result with MongoDB `_id` reference

### 5. API Layer (`app/api/`)

#### `chat_routes.py` (MAJOR REFACTOR)

**POST /chat**
```python
Request:
{
  "session_id": "optional-uuid",
  "message": "string"
}

Response:
{
  "session_id": "uuid",
  "assistant": "string"
}
```

**Implementation**:
1. Extract `session_id` from request (generate if missing)
2. Load state from MongoDB via `session_service`
3. Add user message to state
4. Run LangGraph agent
5. Save updated state to MongoDB
6. Save chat history to MongoDB
7. Return response with `session_id` and assistant message

**GET /chat/history**
- List all chat histories (for sidebar)
- Returns: `[{session_id, title, created_at, updated_at}]`

**GET /chat/history/{session_id}**
- Get full chat history for a session
- Returns: `{session_id, title, messages, created_at, updated_at}`

**GET /sessions/{session_id}**
- Get raw LangGraph state (debug/admin)
- Returns: Full `ChatAgentState` serialized

#### `routes.py` (Keep existing, enhance)
- `POST /reddit/search-with-comments`: Save results to MongoDB
- Add `GET /reddit/crawls/{crawl_id}`: Get saved crawl result

### 6. Configuration (`app/core/config.py`)

Add MongoDB settings:
```python
MONGODB_URI: str = Field(default="mongodb://localhost:27017", env="MONGODB_URI")
MONGODB_DB_NAME: str = Field(default="reddit_crawler", env="MONGODB_DB_NAME")
```

### 7. Main Application (`app/main.py`)

- Initialize MongoDB connection on startup
- Add CORS middleware:
  - Origins: `["http://localhost:3000"]`
  - Methods: `["GET", "POST"]`
  - Headers: `["Content-Type"]`
- Add database health check endpoint

### 8. Dependencies (`requirements.txt`)

Add:
- `motor>=3.3.0` (async MongoDB driver)
- `pymongo>=4.6.0` (sync MongoDB driver, used by motor)

## MongoDB Collections Structure

### `user_sessions` Collection
```python
{
  "_id": ObjectId,
  "session_id": str (UUID, indexed, unique),
  "state": dict (serialized ChatAgentState),
  "created_at": datetime,
  "last_accessed": datetime
}
```

### `chat_history` Collection
```python
{
  "_id": ObjectId,
  "session_id": str (UUID, indexed),
  "title": str (auto-generated from first message),
  "messages": List[dict] (serialized ChatMessage),
  "created_at": datetime,
  "updated_at": datetime
}
```

### `crawl_results` Collection
```python
{
  "_id": ObjectId,
  "search_query": str,
  "subreddits": List[str],
  "posts": List[dict] (serialized PostResponse),
  "metadata": dict (postLimit, commentLimit, sort, time),
  "created_at": datetime
}
```

## Key Files to Create/Modify

### New Files:
- `app/database/__init__.py`
- `app/database/connection.py` - MongoDB async client
- `app/database/models/__init__.py`
- `app/database/models/session_model.py` - UserSession document
- `app/database/models/chat_history_model.py` - ChatHistory document
- `app/database/models/crawl_result_model.py` - CrawlResult document
- `app/core/session.py` - Session management service
- `app/repositories/__init__.py`
- `app/repositories/session_repository.py` - Session CRUD
- `app/repositories/chat_repository.py` - Chat history CRUD
- `app/repositories/crawl_repository.py` - Crawl results CRUD

### Modified Files:
- `app/core/config.py` - Add MongoDB settings
- `app/main.py` - Add CORS, MongoDB initialization
- `app/api/chat_routes.py` - Complete refactor for session-based flow
- `app/api/routes.py` - Add GET endpoint for crawl results
- `app/services/reddit_service.py` - Save crawl results to MongoDB
- `app/services/langgraph_agent.py` - Add callback to save chat history
- `requirements.txt` - Add motor and pymongo
- `.env.example` - Add MONGODB_URI and MONGODB_DB_NAME

## LangGraph State Management

### Current State Model (Already Correct)
`ChatAgentState` uses Pydantic `BaseModel`:
- `messages: List[ChatMessage]`
- `questions_asked: int`
- `user_answers: Dict[str, Any]`
- `ready_to_crawl: bool`
- `crawl_result: Optional[SearchWithCommentsResponse]`
- `analysis: Optional[str]`

### State Persistence Flow
1. Load state from MongoDB → `ChatAgentState(**state_dict)`
2. Run LangGraph → Returns updated state
3. Serialize state → `state.model_dump()` or `state.dict()`
4. Save to MongoDB → Store as dict in `user_sessions.state`

## API Endpoints Summary

### Chat Endpoints
- `POST /chat` - Main chat endpoint (session-based)
- `GET /chat/history` - List all chats
- `GET /chat/history/{session_id}` - Get specific chat
- `GET /sessions/{session_id}` - Get raw state (debug)

### Reddit Endpoints
- `POST /reddit/search-with-comments` - Crawl Reddit (saves to MongoDB)
- `GET /reddit/crawls/{crawl_id}` - Get saved crawl result

## Error Handling

- **Missing session_id**: Generate new one
- **Invalid session_id**: Return 404
- **MongoDB connection failure**: Return 503
- **LangGraph errors**: Return 500 with error message
- **Validation errors**: Return 422 with details

## Environment Variables

```bash
# Existing
APIFY_TOKEN=...
APIFY_ACTOR=apify/reddit-scraper
GOOGLE_API_KEY=...

# New
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=reddit_crawler
```

## Testing Considerations

- Session persistence across requests
- LangGraph state serialization/deserialization
- MongoDB connection handling
- CORS headers verification
- Error scenarios (invalid session, DB down, etc.)

## Next.js Integration Points

1. **Frontend sends**: `{session_id?: string, message: string}`
2. **Backend returns**: `{session_id: string, assistant: string}`
3. **Frontend stores**: `session_id` in localStorage or state
4. **Frontend calls**: `GET /chat/history` to populate sidebar
5. **Frontend calls**: `GET /chat/history/{session_id}` to resume chat