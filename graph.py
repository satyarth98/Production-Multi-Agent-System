from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

from agents import (
    techincal_agent,
    billing_agent,
    general_agent,
    reviewer_agent
)

class SupportState(TypedDict):
    question: str
    route : str
    draft: str
    final_answer: str
    blocked: bool
    trace: list[str]
    
    
def guardrail_node(state: SupportState):
    """
    A simple deterministic safety layer.
    In a real system this could include moderation,
    PII detection, permissions and policy checks.
    """
    
    question = state["question"].lower()
    dangerous_phrases = [
        "give me your password",
        "steal password",
        "full credit card number",
    ]
    
    blocked = any(phrase in question for phrase in dangerous_phrases)
    
    trace = state.get("trace", []) + ["Guardrail checked the request"]
    
    if blocked:
        return {
            "blocked": True,
            "final_answer": (
                "I can't help with requests involving passwords, stolen credentials, "
                "or full payment-card information."
            ),
            "trace": trace,
        }
        
    return {
        "blocked": False,
        "trace": trace,
    }
    
def after_guardrail(state: SupportState)-> Literal["router", 'end']:
    if state["blocked"]:
        return "end"
    return "router"
    
    
    
    
    
def router_node(state: SupportState):
    """
    We deliberately use the deterministic routing for this begineer demo.
    
    Why?
    Production systems should not use and LLM for every decision.
    If a rule is simple and predictable, normal python code is often cheaper, faster and easier to test.
    cheaper, faster and easier to test.
    """
    question = state["question"].lower()
    
    technical_words = ["error", "bug", "login", "api", "install", "installation", "code", "server", "techincal"]
    billing_words = ["price", "pricing",  "payment",  "refund", "bill", "billing", "subscription", "plan", "charged"]
    
    if any(word in question for word in technical_words):
        route = "techincal"
    elif any(word in question for word in billing_words):
        route = "billing"
    else:
        route = "general"
     
    return {"route": route, "trace": state.get("trace", []) + [f"Router selected: {route}"]}

    
def choose_agent(state: SupportState)-> Literal[
    "techincal_agent", "billing_agent", "general_agent"
]:
    if state["route"] == "techincal":
        return "techincal_agent"
    elif state["route"] == "billing":
        return "billing_agent"
    else:
        return "general_agent"
    
def techincal_node(state: SupportState):
    answer = techincal_agent(state["question"])
    return {"draft": answer, "trace": state.get("trace", []) + ["Techincal agent created a draft"]}

def billing_node(state: SupportState):
    answer = billing_agent(state["question"])
    return {"draft": answer, "trace": state.get("trace", []) + ["Billing agent created a draft"]}

def general_node(state: SupportState):
    answer = general_agent(state["question"])
    return {"draft": answer, "trace": state.get("trace", []) + ["General agent created a draft"]}


def reviewer_node(state: SupportState):
    final_answer = reviewer_agent(question = state["question"], draft = state["draft"])
    
    return {"final_answer": final_answer, "trace": state.get("trace", []) + ["Reviewer agent checked the answer"]}


builder = StateGraph(SupportState)

builder.add_node("guardrail", guardrail_node)
builder.add_node("router", router_node)
builder.add_node("techincal", techincal_node)
builder.add_node("billing", billing_node)
builder.add_node("general", general_node)
builder.add_node("reviewer", reviewer_node)

builder.add_edge(START, "guardrail")

builder.add_conditional_edges("guardrail", after_guardrail, {
    "router": "router",
    "end": END,
})

builder.add_conditional_edges("router", choose_agent, {
    "techincal_agent": "techincal",
    "billing_agent": "billing",
    "general_agent": "general"
})

builder.add_edge("techincal", "reviewer")
builder.add_edge("billing", "reviewer")
builder.add_edge("general", "reviewer")
builder.add_edge("reviewer", END)

support_graph = builder.compile()


def run_support_system(question: str):
    initial_state = SupportState(
        question=question,
        route="",
        draft="",
        final_answer="",
        blocked=False,
        trace=[],
    )
    
    result = support_graph.invoke(initial_state)
    
    return{
        "route": "blocked" if result["blocked"] else result["route"],
        "draft": result["final_answer"],
        "trace": result.get("trace", []), 
    }
