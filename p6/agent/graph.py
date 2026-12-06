"""Main graph and its subgraphs.

  planner  (ReAct subgraph: llm <-> tools)          reads results, plans deployment experiments (JSON)
  experiment (subgraph, one per format, in PARALLEL via Send):  check_cache -> infer -> score -> log
  aggregate  (subgraph):                             latency -> tables -> pareto
  analyst  (ReAct subgraph: llm <-> tools)          reads the tables, writes the analysis, may ask for round 2
  report                                            agent_report.md
"""
import json, operator, re, time
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import REMOVE_ALL_MESSAGES, add_messages
from langgraph.types import Send

from . import tools as T
from .llm import ANALYST_TOOLS, PLANNER_TOOLS, react_subgraph

THREADS = [1, 2, 4]


class State(TypedDict, total=False):
    messages: Annotated[list, add_messages]       # shared with the two ReAct subgraphs
    sample: int
    max_rounds: int
    round: int
    plan: list
    planner_notes: str
    results: Annotated[list, operator.add]        # appended by the parallel experiment subgraphs
    deploy_rows: list
    ablation_md: str
    pareto: dict
    analysis: str
    more: list
    llm_name: str


def first_json(text, kind):
    m = re.search(r"\[.*\]" if kind == "list" else r"\{.*\}", text or "", re.S)
    try: return json.loads(m.group(0)) if m else None
    except Exception: return None


def last_text(s):
    return next((m.content for m in reversed(s.get("messages", [])) if m.type == "ai" and m.content), "")


# ================================================================== experiment subgraph
class ExpIn(TypedDict):
    cfg: dict
    sample: int


class ExpOut(TypedDict):
    results: Annotated[list, operator.add]


class ExpState(TypedDict, total=False):
    cfg: dict
    sample: int
    dets: list
    metrics: dict
    t0: float
    results: Annotated[list, operator.add]


def exp_check_cache(s: ExpState):
    m = T.cached_accuracy(s["cfg"]["format"], s["sample"])
    return {"metrics": m, "t0": time.time()} if m else {"t0": time.time()}


def exp_route(s: ExpState):
    return "log" if s.get("metrics") else "infer"


def exp_infer(s: ExpState):
    return {"dets": T.predict(s["cfg"]["format"], s["sample"])}


def exp_score(s: ExpState):
    return {"metrics": T.score(s["cfg"]["format"], s["dets"], s["sample"])}


def exp_log(s: ExpState):
    p = {"format": s["cfg"]["format"], "images": s["sample"], "conf": 0.001, "max_det": 100, "imgsz": 640,
         "backend": "ncnn" if s["cfg"]["format"].startswith("ncnn") else "onnxruntime"}
    T.log_experiment("accuracy", p, s["metrics"])
    return {"results": [{"cfg": s["cfg"], "accuracy": s["metrics"], "seconds": round(time.time() - s["t0"], 1)}]}


def experiment_subgraph():
    g = StateGraph(ExpState, input_schema=ExpIn, output_schema=ExpOut)
    for n, f in [("check_cache", exp_check_cache), ("infer", exp_infer), ("score", exp_score), ("log", exp_log)]:
        g.add_node(n, f)
    g.add_edge(START, "check_cache"); g.add_conditional_edges("check_cache", exp_route, ["infer", "log"])
    g.add_edge("infer", "score"); g.add_edge("score", "log"); g.add_edge("log", END)
    return g.compile(name="experiment")


# ================================================================== aggregation subgraph
class AggIn(TypedDict):
    results: list
    sample: int


class AggOut(TypedDict):
    deploy_rows: list
    ablation_md: str
    pareto: dict


class AggState(TypedDict, total=False):
    results: list
    sample: int
    deploy_rows: list
    ablation_md: str
    pareto: dict


def agg_latency(s: AggState):
    """Latency per format x threads, measured one after another (parallel timings would disturb each other)."""
    rows, seen = [], set()
    for r in s["results"]:
        f = r["cfg"]["format"]
        for t in r["cfg"]["threads"]:
            if (f, t) in seen: continue
            seen.add((f, t)); lat = T.run_latency(f, t, min(s["sample"], 100))
            rows.append({"format": f, "threads": t, "mask_mAP50_95": r["accuracy"]["segm"]["mAP50_95"],
                         "mask_mAP50": r["accuracy"]["segm"]["mAP50"], "p50_ms": lat["p50_ms"], "p95_ms": lat["p95_ms"],
                         "fps": lat["fps"], "size_MB": lat["size_MB"]})
    ref = next((r["mask_mAP50_95"] for r in rows if r["format"] == "onnx_fp32"), None)
    for r in rows: r["mAP_delta_vs_fp32_pts"] = round(100 * (r["mask_mAP50_95"] - ref), 2) if ref is not None else None
    return {"deploy_rows": rows}


def agg_tables(s: AggState):
    return {"ablation_md": T.build_ablation_table()}


def agg_pareto(s: AggState):
    wf = T.ROOT / "p6/watts.json"
    rows = [dict(r) for r in s["deploy_rows"]]
    par = T.make_pareto(rows, json.load(open(wf)) if wf.exists() else None)
    keys = ["format", "threads", "mask_mAP50_95", "mask_mAP50", "mAP_delta_vs_fp32_pts", "p50_ms", "p95_ms", "fps",
            "size_MB", "joules_per_image", "fps_per_watt"]
    with open(T.OUT / "deploy_results.csv", "w") as f:
        f.write(",".join(keys) + "\n")
        for r in rows: f.write(",".join(str(r.get(k)) for k in keys) + "\n")
    return {"pareto": par, "deploy_rows": rows}


def aggregate_subgraph():
    g = StateGraph(AggState, input_schema=AggIn, output_schema=AggOut)
    for n, f in [("latency", agg_latency), ("tables", agg_tables), ("pareto", agg_pareto)]: g.add_node(n, f)
    g.add_edge(START, "latency"); g.add_edge("latency", "tables"); g.add_edge("tables", "pareto"); g.add_edge("pareto", END)
    return g.compile(name="aggregate")


# ================================================================== main graph nodes
PLANNER_SYS = ("You are a scientific agent for an edge-AI study: beach-litter instance segmentation (YOLO26n-seg) that "
               "must run on a phone CPU. Use your tools to read the training results and the available model formats, "
               "then plan deployment experiments. One experiment = one format + a list of CPU thread counts among "
               "[1, 2, 4]. Goals: (1) measure the accuracy lost by quantization (fp16, int8) against fp32, (2) find the "
               "best accuracy / latency / size trade-off. Think step by step, then END with a JSON list only, e.g. "
               '[{"format": "ncnn_fp16", "threads": [2, 4], "why": "..."}].')
ANALYST_SYS = ("You are the analyst of an edge-AI study. Use your tools to read the deployment results and the ablation "
               "table. Write a short analysis (max 220 words): quantization loss (fp16/int8 vs fp32, in mAP points), "
               "latency and size, the Pareto front, and which format to deploy on a phone CPU and why. Latency was "
               "measured on a laptop CPU. If an important configuration is missing, end with a JSON object "
               '{"more": [{"format": "...", "threads": [..]}]}; otherwise end with {"more": []}.')


def plan_prompt(s: State):
    fmts = [f["format"] for f in T.list_model_formats()]
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), SystemMessage(PLANNER_SYS),
                         HumanMessage(f"Formats available: {fmts}. Evaluation sample: {s['sample']} clean-test images. "
                                      f"Plan the experiments.")], "round": s.get("round", 1)}


def parse_plan(s: State):
    fmts = [f["format"] for f in T.list_model_formats()]
    text = last_text(s); plan = first_json(text, "list") or [{"format": f, "threads": [4]} for f in fmts]
    clean = []
    for p in plan:
        if isinstance(p, dict) and p.get("format") in fmts and p["format"] not in [c["format"] for c in clean]:
            th = sorted({int(t) for t in (p.get("threads") or [4]) if str(t).isdigit() and int(t) in THREADS}) or [4]
            clean.append({"format": p["format"], "threads": th, "why": p.get("why", "")})
    if "onnx_fp32" in fmts and "onnx_fp32" not in [c["format"] for c in clean]:   # the reference for the quantization loss
        clean.append({"format": "onnx_fp32", "threads": [4], "why": "FP32 reference for the quantization loss"})
    T.log_experiment("plan", {"round": s.get("round", 1)}, {"plan": clean})
    return {"plan": clean, "planner_notes": text}


def dispatch(s: State):
    """Fan-out: one experiment subgraph per planned format, run in parallel."""
    return [Send("experiment", {"cfg": c, "sample": s["sample"]}) for c in s["plan"]]


def analyst_prompt(s: State):
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), SystemMessage(ANALYST_SYS),
                         HumanMessage(f"Round {s.get('round', 1)}. Pareto front: {s['pareto']['front']}. Analyse.")]}


def parse_analysis(s: State):
    text = last_text(s); rnd = s.get("round", 1)
    more = (first_json(text, "dict") or {}).get("more", []) if rnd < s["max_rounds"] else []
    done = {(r["format"], r["threads"]) for r in s["deploy_rows"]}
    fmts = [f["format"] for f in T.list_model_formats()]
    more = [{"format": m["format"], "threads": [int(t) for t in m.get("threads", [4]) if int(t) in THREADS] or [4]}
            for m in more if isinstance(m, dict) and m.get("format") in fmts]
    more = [m for m in more if any((m["format"], t) not in done for t in m["threads"])]
    if more: T.log_experiment("plan", {"round": rnd + 1, "asked_by": "analyst"}, {"plan": more})
    return {"analysis": text, "more": more, "round": rnd + 1}


def after_analysis(s: State):
    if s.get("more"):
        return [Send("experiment", {"cfg": m, "sample": s["sample"]}) for m in s["more"]]
    return "report"


def report(s: State):
    rows = s["deploy_rows"]
    tab = ["| Format | Threads | Mask mAP50-95 | Δ vs FP32 (pts) | p50 ms | p95 ms | FPS | Size MB | J/image |",
           "|---|---|---|---|---|---|---|---|---|"]
    tab += [f"| {r['format']} | {r['threads']} | {r['mask_mAP50_95']} | {r['mAP_delta_vs_fp32_pts']} | {r['p50_ms']} | "
            f"{r['p95_ms']} | {r['fps']} | {r['size_MB']} | {r.get('joules_per_image') or '—'} |" for r in rows]
    md = (f"# P6 agent report\n\nModel: P3 final (seed 0). {len(rows)} deployment experiments on {s['sample']} clean-test "
          f"images, {s.get('round', 2) - 1} round(s). LLM: {s.get('llm_name', 'none (no-LLM mode)')}. "
          f"Latency on a laptop CPU (100 images per configuration).\n\n## Plan (planner)\n\n{s.get('planner_notes', '')}\n\n"
          f"## Deployment experiments\n\n" + "\n".join(tab) +
          f"\n\nPareto front: {s['pareto']['front']} — `pareto.png`.\n\n## Ablation (built automatically)\n\n{s['ablation_md']}\n"
          f"## Analysis (analyst)\n\n{s['analysis']}\n")
    (T.OUT / "agent_report.md").write_text(md)
    return {}


# ------------------------------------------------------------------ no-LLM stand-ins (same place in the graph)
def rule_planner(s: State):
    fmts = [f["format"] for f in T.list_model_formats()]
    return {"messages": [AIMessage(json.dumps([{"format": f, "threads": [1, 2, 4] if f == "ncnn_fp16" else [4]} for f in fmts]))]}


def rule_analyst(s: State):
    rows = s["deploy_rows"]; best = max(rows, key=lambda r: r["mask_mAP50_95"]); fast = min(rows, key=lambda r: r["p50_ms"])
    return {"messages": [AIMessage(f"No-LLM mode. Most accurate: {best['format']} ({best['mask_mAP50_95']}). Fastest: "
                                   f"{fast['format']} {fast['threads']} threads ({fast['p50_ms']} ms). "
                                   f"Pareto front: {s['pareto']['front']}. {{\"more\": []}}")]}


def build(llm=None):
    g = StateGraph(State)
    g.add_node("plan_prompt", plan_prompt)
    g.add_node("planner", react_subgraph(llm, PLANNER_TOOLS, "planner") if llm else rule_planner)
    g.add_node("parse_plan", parse_plan)
    g.add_node("experiment", experiment_subgraph())
    g.add_node("aggregate", aggregate_subgraph())
    g.add_node("analyst_prompt", analyst_prompt)
    g.add_node("analyst", react_subgraph(llm, ANALYST_TOOLS, "analyst") if llm else rule_analyst)
    g.add_node("parse_analysis", parse_analysis)
    g.add_node("report", report)
    g.add_edge(START, "plan_prompt"); g.add_edge("plan_prompt", "planner"); g.add_edge("planner", "parse_plan")
    g.add_conditional_edges("parse_plan", dispatch, ["experiment"])
    g.add_edge("experiment", "aggregate"); g.add_edge("aggregate", "analyst_prompt")
    g.add_edge("analyst_prompt", "analyst"); g.add_edge("analyst", "parse_analysis")
    g.add_conditional_edges("parse_analysis", after_analysis, ["experiment", "report"])
    g.add_edge("report", END)
    return g.compile(name="p6_agent")
