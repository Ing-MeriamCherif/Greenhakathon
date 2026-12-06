"""The LLM (Groq) and the ReAct subgraph: llm -> tools -> llm ... until the model answers without a tool call."""
import json, os, urllib.request

from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from . import tools as T

MAX_STEPS = 8


def groq_key():
    k = os.environ.get("GROQ_API_KEY"); env = T.ROOT / ".env"
    if not k and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("GROQ_API_KEY="): k = line.split("=", 1)[1].strip().strip('"').strip("'")
    return k


def pick_model(key):
    """GROQ_MODEL if set; otherwise the best tool-calling model available on the account."""
    if os.environ.get("GROQ_MODEL"): return os.environ["GROQ_MODEL"]
    # Groq's Cloudflare front rejects Python's default urllib User-Agent (error 1010): send our own
    req = urllib.request.Request("https://api.groq.com/openai/v1/models",
                                 headers={"Authorization": f"Bearer {key}", "User-Agent": "karaxis-p6-agent/1.0"})
    try:
        ids = [m["id"] for m in json.load(urllib.request.urlopen(req, timeout=20))["data"]]
    except Exception as e:
        print(f"could not list Groq models ({e}); using openai/gpt-oss-120b")
        return "openai/gpt-oss-120b"
    for pref in ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "moonshotai/kimi-k2-instruct", "qwen/qwen3-32b"]:
        if pref in ids: return pref
    big = [i for i in ids if any(s in i for s in ("120b", "70b", "32b")) and "guard" not in i]
    return (big or ids)[0]


def make_llm():
    key = groq_key()
    if not key: return None
    from langchain_groq import ChatGroq
    return ChatGroq(model=pick_model(key), api_key=key, temperature=0)


# ------------------------------------------------------------------ tools the LLM can call
@tool
def read_training_results() -> list:
    """Mean and std over seeds of every training experiment (P2, ablation, P3, P3 final, control) on the clean test."""
    return T.read_training_results()


@tool
def list_model_formats() -> list:
    """Exported versions of the final model (onnx_fp32, onnx_int8, ncnn_fp32, ncnn_fp16) and their sizes in MB."""
    return T.list_model_formats()


@tool
def read_deploy_results() -> str:
    """Accuracy (COCO mask mAP), accuracy change vs FP32, latency p50/p95, FPS and size of every deployment experiment."""
    p = T.OUT / "deploy_results.csv"; return p.read_text() if p.exists() else "none yet"


@tool
def read_ablation_table() -> str:
    """The ablation table built automatically from the training summaries (Markdown)."""
    p = T.OUT / "ablation_table.md"; return p.read_text() if p.exists() else "none yet"


PLANNER_TOOLS = [read_training_results, list_model_formats]
ANALYST_TOOLS = [read_deploy_results, read_ablation_table]


def react_subgraph(llm, tools, name):
    """ReAct as a LangGraph subgraph: 'llm' reasons and may call tools; 'tools' runs them; loop until a plain answer."""
    model = llm.bind_tools(tools)

    def call_llm(s: MessagesState):
        return {"messages": [model.invoke(s["messages"])]}

    def route(s: MessagesState):
        last = s["messages"][-1]
        steps = sum(1 for m in s["messages"] if m.type == "ai")
        return "tools" if getattr(last, "tool_calls", None) and steps < MAX_STEPS else END

    g = StateGraph(MessagesState)
    g.add_node("llm", call_llm); g.add_node("tools", ToolNode(tools))
    g.add_edge(START, "llm"); g.add_conditional_edges("llm", route, ["tools", END]); g.add_edge("tools", "llm")
    return g.compile(name=name)
