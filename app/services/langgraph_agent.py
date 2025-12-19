import os
from typing import Dict, Any, List, Literal
from langgraph.graph import StateGraph, END
from app.models.chat_state import ChatAgentState, ChatMessage
from app.services.reddit_service import run_search_with_comments_scraper
from app.models.request import SearchWithCommentsRequest
from app.models.response import SearchWithCommentsResponse
from app.core.config import settings
import google.generativeai as genai
import json
import traceback

# Configure Gemini
api_key = settings.GOOGLE_API_KEY
if not api_key:
    print("CRITICAL USER ERROR: GOOGLE_API_KEY is not set in settings/env!")
else:
    print(f"DEBUG: GOOGLE_API_KEY loaded: {api_key[:5]}...")

genai.configure(api_key=api_key)
# use a more stable model name (based on verification script)
model = genai.GenerativeModel('gemini-flash-latest')

def get_latest_user_message(state: ChatAgentState) -> str:
    for msg in reversed(state.messages):
        if msg.role == "user":
            return msg.content
    return ""

def process_user_input(state: ChatAgentState) -> Dict[str, Any]:
    """
    Analyzes the user's latest message to extract information and update the state.
    """
    user_msg = get_latest_user_message(state)
    current_answers = state.user_answers
    
    prompt = f"""
    You are an intelligent assistant extracting search parameters for a Reddit crawler.
    Current known parameters: {json.dumps(current_answers)}
    
    User just said: "{user_msg}"
    
    Update the parameters based on the user's message.
    The parameters we are looking for are:
    - search_query (the topic to search for)
    - subreddits (JSON list of strings, e.g. ["machinelearning", "artificialintelligence"])
    - time_filter (day, week, month, year, all)
    - sort_by (relevance, hot, top, new, comments)
    - post_limit (number of posts)
    
    Return a valid JSON object with the UPDATED parameters only. 
    If the user didn't provide new info for a field, do not include it or keep the old value if you are reiterating.
    Just return the JSON.
    """
    
    print(f"DEBUG: Processing user input: {user_msg}")
    
    try:
        response = model.generate_content(prompt)
        # simplistic cleanup if the model returns markdown code blocks
        text = response.text.strip()
        print(f"DEBUG: LLM Response raw: {text}")

        if text.startswith("```json"):
            text = text[7:]
        if text.endswith("```"):
            text = text[:-3]
        
        new_params = json.loads(text)
        print(f"DEBUG: Parsed params: {new_params}")
        
        updated_answers = current_answers.copy()
        updated_answers.update(new_params)
        
        return {"user_answers": updated_answers}
    except Exception as e:
        print(f"Error processing input: {e}")
        traceback.print_exc()
        return {}

def generate_question(state: ChatAgentState) -> Dict[str, Any]:
    """
    Generates a follow-up question to clarify search intent.
    """
    answers = state.user_answers
    try:
        prompt = f"""
        You are a helpful assistant trying to gather details to crawl Reddit.
        Current known details: {json.dumps(answers)}
        
        We MUST have:
        1. A clear search query or topic.
        2. Target subreddits (default to 'all' if unsure, but ask can specific ones).
        3. Time filter (day, week, month, etc).
        
        We have asked {state.questions_asked} questions so far.
        We MUST ask at least 3 questions total before crawling.
        
        Generate a polite, single clarification question to ask the user.
        If we have not asked 3 questions yet, ask for something specific or general preferences.
        If we have asked 3 questions but are missing critical info (like search query), ask for that.
        """
        
        response = model.generate_content(prompt)
        question_text = response.text.replace("Assistant:", "").strip()
        
        # Add to messages
        new_msg = ChatMessage(role="assistant", content=question_text)
        
        return {
            "messages": [new_msg],
            "questions_asked": state.questions_asked + 1
        }
    except Exception as e:
        # trace failure
        traceback.print_exc()
        return {
            "messages": [ChatMessage(role="assistant", content="I encountered an internal error processing your request. Please check the server logs.")],
            "questions_asked": state.questions_asked + 1
        }

def should_crawl(state: ChatAgentState) -> Literal["generate_question", "crawl_reddit"]:
    """
    Decides whether to crawl or ask more questions.
    """
    # Force at least 3 questions
    if state.questions_asked < 3:
        return "generate_question"
    
    # Validation logic (simple check for search query)
    if "search_query" not in state.user_answers or not state.user_answers["search_query"]:
        return "generate_question"
        
    return "crawl_reddit"

def crawl_reddit(state: ChatAgentState) -> Dict[str, Any]:
    """
    Executes the crawl.
    """
    answers = state.user_answers
    
    try:
        # Map answers to SearchWithCommentsRequest
        subreddits_val = answers.get("subreddits", ["all"])
        print(f"DEBUG: subreddits value: {subreddits_val} type: {type(subreddits_val)}")
        
        # Ensure subreddits is a list
        if isinstance(subreddits_val, str):
            if "," in subreddits_val:
                subreddits_val = [s.strip() for s in subreddits_val.split(",")]
            else:
                subreddits_val = [subreddits_val]
        
        # If the list is empty (e.g. user intent was "all" but LLM returned []), default to all
        if not subreddits_val:
            subreddits_val = ["all"]
        
        req = SearchWithCommentsRequest(
            search=answers.get("search_query", "AI Agents"),
            subreddits=subreddits_val, # The service expects a list
            postLimit=int(answers.get("post_limit", 5)),
            commentLimit=5,
            sort="top", # Simplification: default to top if not strictly new/top
            time=answers.get("time_filter", "week") # Map time_filter correctly
        )
        
        # Refine mapping if possible (e.g. if user said "new", validation required)
        # But for now, we trust the happy path or defaults.
    
        print(f"DEBUG: Crawling with {req}")
        result = run_search_with_comments_scraper(req)
        return {"crawl_result": result, "ready_to_crawl": True}
    except Exception as e:
        print(f"Detailed Error in crawl_reddit: {e}")
        traceback.print_exc()
        error_msg = f"Error crawling Reddit: {str(e)}"
        return {"analysis": error_msg}

def analyze_and_respond(state: ChatAgentState) -> Dict[str, Any]:
    """
    Analyzes the crawl result and sends the final response.
    """
    if not state.crawl_result:
        return {"messages": [ChatMessage(role="assistant", content="I failed to get data from Reddit.")]}
        
    posts = state.crawl_result.posts
    
    # Serialize posts for the LLM (truncate to avoid context limits if needed)
    posts_data = []
    for p in posts:
        posts_data.append({
            "title": p.title,
            "subreddit": p.subreddit,
            "score": p.score,
            "text": p.text[:500] if p.text else "",
            "comments": [c.commentText[:200] for c in p.comments[:3]]
        })
    
    prompt = f"""
    You are a Reddit Analyst specializing in Customer Research.
    User Query: {state.user_answers.get('search_query', 'Unknown')}
    
    Reddit Data: {json.dumps(posts_data)}
    
    Please analyze this data to extract Customer Insights in the following three categories:
    
    1. **DREAMS (What they want to achieve)**:
       - What are successful outcomes for them?
       - What are they trying to build, learn, or become?
       
    2. **PAIN (What they are frustrated about)** [MOST IMPORTANT]:
       - What specific problems are blocking them?
       - What tools or processes are failing them and why?
       - Look for words like "hate", "frustrating", "broken", "annoying", "difficult".
       - Be very specific about technical or workflow pain points.
       
    3. **UNCERTAINTY (What makes them hesitate)**:
       - What risks are they afraid of?
       - Why are they hesitating to take action or adopt new tools?
       - What questions do they keep asking?
    
    Format the output clearly with these headings. Prioritize the PAIN section.
    """
    
    try:
        response = model.generate_content(prompt)
        final_answer = response.text
        
        return {
            "messages": [ChatMessage(role="assistant", content=final_answer)],
            "analysis": final_answer
        }
    except Exception as e:
        return {"messages": [ChatMessage(role="assistant", content=f"I encountered an error analyzing the data: {e}")]}

# Build the Graph
workflow = StateGraph(ChatAgentState)

# Add nodes
workflow.add_node("process_user_input", process_user_input)
workflow.add_node("generate_question", generate_question)
workflow.add_node("crawl_reddit", crawl_reddit)
workflow.add_node("analyze_and_respond", analyze_and_respond)

# Set entry point
workflow.set_entry_point("process_user_input")

# Edges
workflow.add_conditional_edges(
    "process_user_input",
    should_crawl,
    {
        "generate_question": "generate_question",
        "crawl_reddit": "crawl_reddit"
    }
)

workflow.add_edge("generate_question", END)
workflow.add_edge("crawl_reddit", "analyze_and_respond")
workflow.add_edge("analyze_and_respond", END)

# Compile
app_graph = workflow.compile()
