import sys
import os

# Create a clean direct-to-code execution script
sys.path.append(os.getcwd())

from app.services.langgraph_agent import app_graph
from app.models.chat_state import ChatAgentState, ChatMessage

def run_agent():
    print("==========================================")
    print("🤖 Reddit Crawler Agent (Standalone Mode)")
    print("==========================================")
    print("Type 'exit' or 'quit' to stop.")
    print("------------------------------------------\n")

    # Initial state
    state = ChatAgentState(
        messages=[],
        questions_asked=0,
        user_answers={},
        ready_to_crawl=False
    )
    
    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit"):
                print("Bye!")
                break
            
            # Update state with user message
            user_msg = ChatMessage(role="user", content=user_input)
            state.messages.append(user_msg)
            
            print("Agent is thinking...", end="\r")
            
            # Invoke the graph directly
            # Note: LangGraph invoke returns a dictionary usually
            final_state_dict = app_graph.invoke(state)
            
            # Convert back to object for next iteration
            if isinstance(final_state_dict, dict):
                state = ChatAgentState(**final_state_dict)
            else:
                state = final_state_dict
                
            # Clear spinner
            print(" " * 30, end="\r")
            
            # Get response
            if state.messages and state.messages[-1].role == "assistant":
                print(f"Assistant: {state.messages[-1].content}\n")
            
            # Check for analysis/errors
            if state.analysis:
                 # It's already printed as the assistant message above, so we don't need to print it again.
                 pass
                 
                 # Optional: Reset flow here?
                 print("(You can continue asking questions or start over by restarting the script.)\n")

        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    run_agent()
