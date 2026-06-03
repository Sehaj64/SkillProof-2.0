from typing import TypedDict, Annotated, Sequence
import operator
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
import json
import os

# Define the State for the Bi-Cameral Engine
class InterviewState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    skill: str
    seniority: str
    resume_context: str
    current_actor_draft: str
    thinker_feedback: str
    approved: bool
    api_key: str

# Node 1: The Actor (Interviewer)
def actor_node(state: InterviewState):
    """Generates the initial interview question or follow-up."""
    api_key = state.get("api_key") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return {"current_actor_draft": "Please configure API Key.", "approved": True}
        
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=api_key.strip())
    
    prompt = f"""You are the Actor (Technical Interviewer) for a {state['seniority']} role.
    Skill to assess: {state['skill']}
    Candidate Context: {state['resume_context']}
    
    Generate a deep, specific technical question. Avoid generic starts like 'Tell me about'.
    """
    
    # If the Thinker rejected the previous draft, incorporate feedback
    if state.get("thinker_feedback"):
        prompt += f"\n\nTHINKER FEEDBACK (You MUST adjust your question based on this):\n{state['thinker_feedback']}"
        
    response = llm.invoke(prompt)
    return {"current_actor_draft": response.content, "approved": False}

# Node 2: The Thinker (Auditor)
def thinker_node(state: InterviewState):
    """Silently audits the Actor's proposed question for depth and lack of hallucination."""
    api_key = state.get("api_key") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return {"approved": True} # Fallback
        
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=api_key.strip())
    
    prompt = f"""You are the Thinker (Senior Auditor). 
    Review the Actor's proposed interview question:
    PROPOSED QUESTION: {state['current_actor_draft']}
    
    CRITERIA:
    1. Is it specific to the {state['seniority']} level?
    2. Does it test real understanding, not just trivia?
    
    Respond in strict JSON format:
    {{"approved": true/false, "feedback": "Your critique here if rejected"}}
    """
    
    response = llm.invoke(prompt)
    try:
        # Extract JSON from potential markdown block
        text = response.content.replace("```json", "").replace("```", "").strip()
        data = json.loads(text)
        return {"approved": data.get("approved", True), "thinker_feedback": data.get("feedback", "")}
    except Exception:
        # If parsing fails, approve to keep the interview flowing
        return {"approved": True, "thinker_feedback": ""}

# Routing logic
def should_continue(state: InterviewState):
    if state["approved"]:
        return "end"
    else:
        return "actor"

# Build the Graph
workflow = StateGraph(InterviewState)

workflow.add_node("actor", actor_node)
workflow.add_node("thinker", thinker_node)

workflow.set_entry_point("actor")
workflow.add_edge("actor", "thinker")
workflow.add_conditional_edges(
    "thinker",
    should_continue,
    {
        "end": END,
        "actor": "actor"
    }
)

bicameral_engine = workflow.compile()
