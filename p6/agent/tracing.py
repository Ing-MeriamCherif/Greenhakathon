"""Local trace of a run: every graph node, subgraph node, tool call and LLM call, with start/end times.

trace.jsonl   one line per event (start / end), with run ids so the call tree can be rebuilt
timeline.png  one bar per node run; the parallel experiment subgraphs show up as overlapping bars
"""
import json, threading, time

from langchain_core.callbacks import BaseCallbackHandler

TOP = ["plan_prompt", "planner", "parse_plan", "experiment", "aggregate", "analyst_prompt", "analyst", "parse_analysis", "report"]
INNER = ["check_cache", "infer", "score", "log", "latency", "tables", "pareto", "llm", "tools"]


class Tracer(BaseCallbackHandler):
    def __init__(self, path):
        self.path, self.lock, self.t0, self.runs = path, threading.Lock(), time.time(), {}
        open(path, "w").close()

    def _w(self, rec):
        rec["t"] = round(time.time() - self.t0, 3)
        with self.lock:
            with open(self.path, "a") as f: f.write(json.dumps(rec, default=str) + "\n")

    def on_chain_start(self, serialized, inputs, *, run_id, parent_run_id=None, metadata=None, name=None, **kw):
        name = name or (serialized or {}).get("name")
        if name not in TOP + INNER: return
        md = metadata or {}
        label = name
        if isinstance(inputs, dict) and isinstance(inputs.get("cfg"), dict): label = f"{name}[{inputs['cfg'].get('format')}]"
        self.runs[str(run_id)] = {"name": name, "label": label, "parent": str(parent_run_id), "start": round(time.time() - self.t0, 3)}
        self._w({"event": "node_start", "node": name, "label": label, "run_id": str(run_id), "parent": str(parent_run_id),
                 "step": md.get("langgraph_step"), "ns": md.get("langgraph_checkpoint_ns") or md.get("checkpoint_ns")})

    def on_chain_end(self, outputs, *, run_id, **kw):
        r = self.runs.get(str(run_id))
        if r: r["end"] = round(time.time() - self.t0, 3); self._w({"event": "node_end", "node": r["name"], "label": r["label"], "run_id": str(run_id)})

    def on_chain_error(self, error, *, run_id, **kw):
        r = self.runs.get(str(run_id))
        if r: r["end"] = round(time.time() - self.t0, 3); self._w({"event": "node_error", "node": r["name"], "error": str(error)[:300]})

    def on_tool_start(self, serialized, input_str, *, run_id, parent_run_id=None, **kw):
        self._w({"event": "tool_start", "tool": (serialized or {}).get("name"), "input": str(input_str)[:300], "run_id": str(run_id)})

    def on_tool_end(self, output, *, run_id, **kw):
        self._w({"event": "tool_end", "output": str(output)[:500], "run_id": str(run_id)})

    def on_chat_model_start(self, serialized, messages, *, run_id, **kw):
        self._w({"event": "llm_start", "model": (kw.get("metadata") or {}).get("ls_model_name"), "n_messages": len(messages[0]), "run_id": str(run_id)})

    def on_llm_end(self, response, *, run_id, **kw):
        g = response.generations[0][0] if response.generations and response.generations[0] else None
        msg = getattr(g, "message", None)
        self._w({"event": "llm_end", "run_id": str(run_id), "text": (getattr(msg, "content", "") or "")[:1500],
                 "tool_calls": [(c["name"], c["args"]) for c in getattr(msg, "tool_calls", []) or []],
                 "usage": (response.llm_output or {}).get("token_usage")})


def timeline(tracer, out_png):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    runs = [r for r in tracer.runs.values() if "end" in r]
    ids = {rid: r for rid, r in tracer.runs.items()}
    # a subgraph node appears twice (the node, and the compiled graph inside it): keep only the outer one
    dup = lambda r: (p := ids.get(r["parent"])) is not None and p["name"] == r["name"]
    top = sorted([r for r in runs if r["name"] in TOP and not dup(r)], key=lambda r: r["start"])
    if not top: return

    def top_of(r):                                   # the top-level node run this inner run belongs to
        seen = 0
        while r and (r["name"] not in TOP or dup(r)) and seen < 20: r = ids.get(r["parent"]); seen += 1
        return r

    col = {"planner": "#4fd1c5", "analyst": "#4fd1c5", "experiment": "#3fd08a", "aggregate": "#e9d6a6", "report": "#ff8a1e"}
    inner_col = {"check_cache": "#9fb8b6", "infer": "#3fd08a", "score": "#127a7a", "log": "#e9f2ee", "latency": "#e9d6a6",
                 "tables": "#9fb8b6", "pareto": "#ff8a1e", "llm": "#4c86ff", "tools": "#b77bff"}
    fig, ax = plt.subplots(figsize=(11, 0.42 * len(top) + 1.6), dpi=130)
    fig.patch.set_facecolor("#021015"); ax.set_facecolor("#06222b")
    for y, r in enumerate(top):
        ax.barh(y, r["end"] - r["start"], left=r["start"], height=0.7, color=col.get(r["name"], "#5a7a80"), alpha=0.35)
        for q in runs:
            if q["name"] in INNER and top_of(q) is r:
                ax.barh(y, max(q["end"] - q["start"], 0.02), left=q["start"], height=0.36, color=inner_col.get(q["name"], "#9fb8b6"))
    ax.set_yticks(range(len(top))); ax.set_yticklabels([r["label"] for r in top], color="#e9f2ee", fontsize=8)
    ax.invert_yaxis(); ax.tick_params(colors="#e9f2ee"); ax.set_xlabel("seconds since start", color="#e9f2ee")
    for s in ax.spines.values(): s.set_color("#9fb8b6")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in inner_col.values()]
    ax.legend(handles, list(inner_col), ncol=9, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.18),
              facecolor="#06222b", edgecolor="#9fb8b6", labelcolor="#e9f2ee")
    ax.set_title("Run timeline: graph nodes (wide bars) and subgraph nodes (thin bars) — overlapping = parallel",
                 color="#e9f2ee", fontsize=10)
    ax.grid(axis="x", color="#9fb8b6", alpha=.15)
    fig.tight_layout(); fig.savefig(out_png, facecolor=fig.get_facecolor()); plt.close(fig)
