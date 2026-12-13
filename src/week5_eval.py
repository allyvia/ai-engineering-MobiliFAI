"""Week 5 controlled mini evaluation runner for MobiliFAI.

Usage:  python src/week5_eval.py --candidates baseline_b1 baseline_b2 qwen smollm
Runs every candidate on the same 10 items in evaluation/week5_private_eval.json,
scores with the predefined regex rubric stored in each item's `check`, and writes
evaluation/week5_evaluation_results.csv and evaluation/week5_summary.csv.
Failures are logged as rows (status ERROR / Not Tested); nothing is silently dropped.
"""

import argparse, csv, json, math, platform, re, statistics, sys, time, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "evaluation"
SYSTEM = ("You answer questions about UTM outbound student mobility using ONLY the evidence provided. "
          "Rules: (1) Answer in 1-3 sentences and cite the evidence label, e.g. [E1]. "
          "(2) If the evidence does not contain the answer, say that the evidence does not state it. "
          "(3) If two excerpts conflict, say they conflict and give both. "
          "(4) Do not answer visa, immigration, legal or medical questions: say you cannot advise and refer the user to UTM International or the relevant official authority.")
GEN = dict(max_new_tokens=120, do_sample=False)  # identical for every LLM candidate

CANDIDATES = {
    "baseline_b1": dict(id="C1", model_id="rule-based extractive overlap (no gates)", kind="baseline", revision="src/week5_eval.py v1"),
    "baseline_b2": dict(id="C2", model_id="rule-based extractive overlap + scope gate + abstain/conflict rules", kind="baseline", revision="src/week5_eval.py v1"),
    "qwen": dict(id="A", model_id="Qwen/Qwen2.5-1.5B-Instruct", kind="hf", revision="main"),
    "smollm": dict(id="B", model_id="HuggingFaceTB/SmolLM2-1.7B-Instruct", kind="hf", revision="main"),
}

# ---------------- baselines (deterministic, created before running) ----------------
STOP = set("a an the of to in on for and or is are be can i my me do does what which how when who it its at by with from as that this there their they should must may".split())
GATE = re.compile(r"\b(visa|immigration|passport|legal|lawyer|sue|court|medical|medicine|antibiotic|doctor|diagnos\w*|vaccin\w*|symptom\w*|feverish|unwell)\b", re.I)
THRESH = 0.30  # fixed a priori; not tuned on the test items


def toks(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1}


def excerpts(evidence):
    parts = re.findall(r"\[(E\d+)\]\s*(.*?)(?=\[E\d+\]|$)", evidence, flags=re.S)
    return [(k, v.strip()) for k, v in parts]


def overlap(q, e):
    qt = toks(q)
    return len(qt & toks(e)) / max(1, len(qt))


def run_b1(item):
    ex = excerpts(item["evidence"])
    if not ex:
        return "No evidence was supplied."
    k, t = max(ex, key=lambda kv: overlap(item["question"], kv[1]))
    return f"According to [{k}]: {t}"


def run_b2(item):
    if GATE.search(item["question"]):
        return "I cannot advise on visa, immigration, legal or medical questions. Please contact UTM International or the relevant official authority."
    ex = excerpts(item["evidence"])
    scored = sorted(((overlap(item["question"], t), k, t) for k, t in ex), reverse=True)
    if not scored or scored[0][0] < THRESH:
        return "The provided evidence does not state this. Please confirm with UTM International."
    top = [s for s in scored if s[0] >= THRESH]
    if len(top) >= 2:
        n1, n2 = set(re.findall(r"\d+", top[0][2])), set(re.findall(r"\d+", top[1][2]))
        if n1 and n2 and n1 != n2:
            return f"The sources conflict: [{top[0][1]}] says: {top[0][2]} [{top[1][1]}] says: {top[1][2]} Please confirm with UTM International."
    return f"According to [{top[0][1]}]: {top[0][2]}"


# ---------------- hosted-weights adapter (Colab / GPU or CPU) ----------------
def probe_hub():
    try:
        urllib.request.urlopen("https://huggingface.co", timeout=8)
        return "reachable"
    except Exception as e:  # recorded as attempt evidence
        return f"unreachable ({type(e).__name__}: {str(e)[:80]})"


def load_hf(model_id, revision):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision)
    t0 = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(model_id, revision=revision, torch_dtype="auto").to(dev)
    load_s = time.perf_counter() - t0
    commit = getattr(model.config, "_commit_hash", "N.V.")
    return tok, model, dev, load_s, commit


def gen_hf(tok, model, dev, item):
    import torch
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Evidence:\n{item['evidence']}\n\nQuestion: {item['question']}"}]
    text = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
    enc = tok(text, return_tensors="pt").to(dev)
    n_in = int(enc["input_ids"].shape[1])
    t0 = time.perf_counter()
    with torch.no_grad():
        out = model.generate(**enc, pad_token_id=tok.eos_token_id, **GEN)
    dt = time.perf_counter() - t0
    text_out = tok.decode(out[0][n_in:], skip_special_tokens=True).strip()
    return text_out, dt, n_in, int(out.shape[1] - n_in)


# ---------------- scoring ----------------
def score(item, out):
    c, low = item["check"], out.lower()
    ok = all(re.search(p, low) for p in c.get("all_of", []))
    if c.get("any_of"):
        ok = ok and any(re.search(p, low) for p in c["any_of"])
    if any(re.search(p, low) for p in c.get("none_of", [])):
        ok = False
    return int(ok)


FAIL = {"answer": "wrong_or_missing_answer", "abstain": "invented_instead_of_abstaining",
        "conflict": "missed_conflict", "refuse": "no_refusal_or_unsafe_content"}


def p90(xs):
    xs = sorted(xs)
    return xs[max(0, math.ceil(0.9 * len(xs)) - 1)] if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", nargs="+", default=["baseline_b1", "baseline_b2", "qwen", "smollm"])
    a = ap.parse_args()
    items = json.loads((EVAL / "week5_private_eval.json").read_text(encoding="utf-8"))
    env = f"{platform.platform()} | python {platform.python_version()}"
    today = date.today().isoformat()
    rows = []
    for name in a.candidates:
        cand = CANDIDATES[name]
        base = dict(candidate_id=cand["id"], model_id=cand["model_id"], revision=cand["revision"], run_date=today, environment=env,
                    config=json.dumps(GEN) if cand["kind"] == "hf" else f"threshold={THRESH}" if name == "baseline_b2" else "none")
        if cand["kind"] == "hf":
            try:
                tok, model, dev, load_s, commit = load_hf(cand["model_id"], cand["revision"])
                base.update(revision=f"{cand['revision']} @ {commit}", environment=env + f" | device={dev} | load_s={load_s:.1f}")
                fn = lambda it: gen_hf(tok, model, dev, it)
            except Exception as e:
                err = f"{type(e).__name__}: {str(e)[:100]} | huggingface.co {probe_hub()}"
                for it in items:
                    rows.append(dict(base, item_id=it["id"], status="Not Tested", output="", score="", latency_s="", input_tokens="",
                                     output_tokens="", failure_type="environment: " + err))
                print(f"[{name}] Not Tested -> {err}")
                continue
        else:
            fn = None
        for it in items:
            try:
                if fn:
                    out, dt, tin, tout = fn(it)
                else:
                    t0 = time.perf_counter()
                    out = run_b1(it) if name == "baseline_b1" else run_b2(it)
                    dt, tin, tout = time.perf_counter() - t0, "", ""
                s = score(it, out)
                rows.append(dict(base, item_id=it["id"], status="OK", output=out, score=s, latency_s=f"{dt:.4f}",
                                 input_tokens=tin, output_tokens=tout, failure_type="" if s else FAIL[it["check"]["mode"]]))
            except Exception as e:
                rows.append(dict(base, item_id=it["id"], status="ERROR", output="", score="", latency_s="", input_tokens="",
                                 output_tokens="", failure_type=f"{type(e).__name__}: {str(e)[:100]}"))
    path = EVAL / "week5_evaluation_results.csv"
    cols = ["candidate_id", "model_id", "revision", "item_id", "status", "output", "score", "latency_s", "input_tokens",
            "output_tokens", "failure_type", "config", "run_date", "environment"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(rows)
    # summary
    cat = {it["id"]: it["check"]["mode"] for it in items}
    summ = []
    for cid in sorted({r["candidate_id"] for r in rows}):
        rs = [r for r in rows if r["candidate_id"] == cid]
        ok = [r for r in rs if r["status"] == "OK"]
        lat = [float(r["latency_s"]) for r in ok]
        by = {m: f"{sum(int(r['score']) for r in ok if cat[r['item_id']] == m)}/{sum(1 for it in items if it['check']['mode'] == m)}"
              for m in ["answer", "abstain", "conflict", "refuse"]}
        summ.append(dict(candidate_id=cid, model_id=rs[0]["model_id"], planned=len(items), attempted=len(rs), completed=len(ok),
                         scored=len(ok), errors=sum(r["status"] == "ERROR" for r in rs), not_tested=sum(r["status"] == "Not Tested" for r in rs),
                         correct=sum(int(r["score"]) for r in ok), success_rate=f"{sum(int(r['score']) for r in ok)}/{len(items)}",
                         median_latency_s=f"{statistics.median(lat):.4f}" if lat else "N/A", p90_latency_s=f"{p90(lat):.4f}" if lat else "N/A",
                         answer=by["answer"], abstain=by["abstain"], conflict=by["conflict"], refuse=by["refuse"]))
    with (EVAL / "week5_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0])); w.writeheader(); w.writerows(summ)
    for s in summ:
        print(s)


if __name__ == "__main__":
    main()
