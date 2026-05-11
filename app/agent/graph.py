from langgraph.graph import StateGraph, END
from app.agent.state import AgentState
from app.agent.nodes import agent_node, tool_node, should_continue, extract_results
from langchain_core.messages import HumanMessage

def build_graph():
    """
    Builds and compiles the LangGraph state machine.

    Nodes = things that do work (agent brain, tools, extractor)
    Edges = how control flows between nodes
    Conditional edges = the router that decides next node dynamically
    """
    graph = StateGraph(AgentState)

    # Add nodes — each is a function that takes state, returns state
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("extract", extract_results)

    # Entry point — always start with the agent thinking
    graph.set_entry_point("agent")

    # Conditional edge from agent:
    # - if agent called a tool → go to "tools" node
    # - if agent finished → go to "extract" node
    graph.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",   # tool call → run the tool
            "end": "extract"    # no tool call → extract and finish
        }
    )

    # After running a tool, always go back to agent to think again
    # This is the loop — agent → tools → agent → tools → ... → extract
    graph.add_edge("tools", "agent")

    # After extracting results, we're done
    graph.add_edge("extract", END)

    # compile() validates the graph structure and returns
    # a runnable object you can call .invoke() on
    return graph.compile()


# Build once at module load time — not on every request
app_graph = build_graph()


def run_agent(job_url: str, jd_text: str = "") -> dict:

    # If user already provided JD text, skip scraping entirely
    if jd_text:
        initial_message = (
            f"Analyse this job posting. URL: {job_url}\n\n"
            f"Job description (already extracted):\n{jd_text}\n\n"
            f"Since jd_text is provided, skip scrape_job_url and start "
            f"directly with search_company_info."
        )
    else:
        initial_message = f"Analyse this job posting: {job_url}"

    initial_state = {
        "job_url": job_url,
        "job_title": "",
        "company_name": "",
        "jd_text": jd_text,  
        "company_research": "",
        "resume_analysis": {},
        "interview_questions": [],
        "cover_letter": "",
        "next_step": "",
        "error": "",
        "error_message": "",
        "messages": [HumanMessage(content=initial_message)]
    }

    config = {"recursion_limit": 25}
    final_state = app_graph.invoke(initial_state, config=config)

    return {
        "job_title": final_state.get("job_title", ""),
        "company_name": final_state.get("company_name", ""),
        "company_research": final_state.get("company_research", ""),
        "resume_analysis": final_state.get("resume_analysis", {}),
        "interview_questions": final_state.get("interview_questions", []),
        "cover_letter": final_state.get("cover_letter", ""),
        "error": final_state.get("error", ""),
        "error_message": final_state.get("error_message", ""),
    }