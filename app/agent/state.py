from typing import TypedDict, Annotated
import operator

class AgentState(TypedDict):
    """
    This is the shared state that flows through every node in the graph.
    Every node receives this state and returns an updated version of it.

    TypedDict means: this dict has specific keys with specific types.
    The agent can read any key and write any key.
    """

    # INPUT — set at the start, never changes
    job_url: str              # the URL the user pasted
    job_title: str            # extracted from the page
    company_name: str         # extracted from the page

    # INTERMEDIATE RESULTS — each node fills in its section
    jd_text: str              # raw job description text scraped from URL
    company_research: str     # what the web search found about the company
    resume_analysis: dict     # match score + gaps from Phase 2's analyse_job()

    # FINAL OUTPUTS — filled in the last nodes
    interview_questions: list[str]
    cover_letter: str

    # AGENT CONTROL — LangGraph uses this to track what happened
    messages: Annotated[list, operator.add]
    # Annotated[list, operator.add] means:
    # when multiple nodes add to messages, they APPEND — not overwrite.
    # This is how LangGraph accumulates the conversation history.

    next_step: str            # which node to run next
    error: str                # if something fails, store the error here
    error_message: str