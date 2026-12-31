from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.agent.diff_parser import parse_diff
from app.agent.reviewer import filter_findings, review_files


class ReviewState(TypedDict):
    """Shared 'clipboard' passed from node to node."""

    raw_diff: str
    files: list[dict]
    draft_findings: list[dict]
    final_findings: list[dict]
    trace_steps: list[str]


def parse_diff_node(state: ReviewState) -> dict:
    files = parse_diff(state["raw_diff"])
    return {
        "files": files,
        "trace_steps": state["trace_steps"] + [f"parse_diff: kept {len(files)} file(s)"],
    }


def review_code_node(state: ReviewState) -> dict:
    drafts = review_files(state["files"])
    return {
        "draft_findings": drafts,
        "trace_steps": state["trace_steps"] + [f"review_code: found {len(drafts)} draft issue(s)"],
    }


def critic_filter_node(state: ReviewState) -> dict:
    finals = filter_findings(state["draft_findings"])
    dropped = len(state["draft_findings"]) - len(finals)
    return {
        "final_findings": finals,
        "trace_steps": state["trace_steps"] + [f"critic_filter: kept {len(finals)}, dropped {dropped} noisy item(s)"],
    }


def build_review_graph():
    graph = StateGraph(ReviewState)
    graph.add_node("parse_diff", parse_diff_node)
    graph.add_node("review_code", review_code_node)
    graph.add_node("critic_filter", critic_filter_node)

    graph.add_edge(START, "parse_diff")
    graph.add_edge("parse_diff", "review_code")
    graph.add_edge("review_code", "critic_filter")
    graph.add_edge("critic_filter", END)

    return graph.compile()


review_graph = build_review_graph()


def run_review_agent(raw_diff: str) -> ReviewState:
    """Convenience entrypoint for workers or tests."""
    return review_graph.invoke(
        {
            "raw_diff": raw_diff,
            "files": [],
            "draft_findings": [],
            "final_findings": [],
            "trace_steps": [],
        }
    )
