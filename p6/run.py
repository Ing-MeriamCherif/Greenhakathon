"""Run the P6 agent. Each run gets its own folder p6/runs/<time>_<llm>/ (p6/runs/latest points to the last one).

  python p6/run.py --sample 803             full clean test, real LLM (GROQ_API_KEY in the environment or .env)
  python p6/run.py --sample 20              small test
  python p6/run.py --sample 803 --no-llm    same graph, planner and analyst replaced by fixed rules
"""
import argparse, json, os, platform, sys, time
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent import tools as T  # noqa: E402
from agent.graph import build  # noqa: E402
from agent.llm import make_llm  # noqa: E402
from agent.tracing import Tracer, timeline  # noqa: E402
from agent.viz import diagram, mermaid  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=20); ap.add_argument("--max-rounds", type=int, default=2)
    ap.add_argument("--workers", type=int, default=2, help="parallel experiment subgraphs (RAM: keep it at 2)")
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()
    llm = None if a.no_llm else make_llm()
    if not a.no_llm and llm is None:
        raise SystemExit("No GROQ_API_KEY (environment or .env). Add it, or run with --no-llm.")
    name = llm.model_name if llm else "none (no-LLM mode)"
    run_dir = T.ROOT / "p6/runs" / (time.strftime("%Y%m%d_%H%M%S") + ("_llm" if llm else "_nollm") + f"_n{a.sample}")
    T.set_out(run_dir)
    latest = T.ROOT / "p6/runs/latest"
    if latest.is_symlink() or latest.exists(): latest.unlink()
    latest.symlink_to(run_dir.name)

    app = build(llm)
    mermaid(app, run_dir); diagram(run_dir / "workflow.png", name)
    tracer = Tracer(run_dir / "trace.jsonl")
    meta = {"args": vars(a), "llm": name, "python": platform.python_version(), "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "versions": {p: version(p) for p in ["langgraph", "langchain-core", "langchain-groq", "onnxruntime", "ncnn", "pycocotools"]}}
    print(f"run {run_dir.name} · LLM: {name}")
    t0 = time.time()
    s = app.invoke({"sample": a.sample, "max_rounds": a.max_rounds, "results": [], "llm_name": name},
                   config={"max_concurrency": a.workers, "callbacks": [tracer], "recursion_limit": 60})
    meta["seconds"] = round(time.time() - t0, 1); meta["rounds"] = s.get("round", 2) - 1
    meta["experiments"] = len(s.get("deploy_rows", [])); meta["pareto_front"] = s.get("pareto", {}).get("front")
    json.dump(meta, open(run_dir / "run_meta.json", "w"), indent=1)
    timeline(tracer, run_dir / "timeline.png")
    print(open(run_dir / "agent_report.md").read())
    print(f"done in {meta['seconds']} s — {run_dir}")


if __name__ == "__main__":
    main()
