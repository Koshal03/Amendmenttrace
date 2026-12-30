"""Synthetic covenant benchmark: generate, solve (baselines), grade. Not expert reviewed."""
import argparse, json, os, random, re
from pathlib import Path

FAMILIES = ["chronology", "definition", "calculation", "evidence", "waiver_conflict_missing", "integrated"]
LEVELS = ["easy", "medium", "hard"]
ROOT = Path("data/benchmark/v1")

def make(n, fam, j, rng):
    level = LEVELS[j % 3]
    f = fam == "integrated"
    test = "2026-06-30"
    t0, t1 = rng.choice([(4.0, 3.5), (3.5, 4.25), (4.5, 3.75)])
    cap0, cap1 = 10, 20
    eff = "2026-04-01" if j % 2 == 0 else "2026-09-30"
    amended = eff <= test
    ebitda, adj, cash = rng.randrange(80, 200), rng.randrange(5, 50), rng.randrange(10, 60)
    change_cap = f or fam == "definition"
    cap = cap1 if (change_cap and amended) else cap0
    thr = t1 if amended else t0
    debt = round((thr + rng.choice([-0.3, 0.3])) * (ebitda + min(adj, ebitda * cap / 100)) + cash)
    actual = round((debt - cash) / (ebitda + min(adj, ebitda * cap / 100)), 2)
    mode = ["waived", "expired", "missing", "conflict"][j % 4] if fam == "waiver_conflict_missing" else ("conflict" if fam == "calculation" or f else None)
    if mode in ("waived", "expired"):  # make it a breach
        debt = round((thr + 0.4) * (ebitda + min(adj, ebitda * cap / 100)) + cash)
        actual = round((debt - cash) / (ebitda + min(adj, ebitda * cap / 100)), 2)
    a1 = f"Amendment No. 1 (signed). Effective date: {eff}. Maximum Net Leverage Ratio is {t1:.2f}."
    if change_cap: a1 += f" EBITDA add-back cap is {cap1}% of EBITDA."
    docs = {
        "agreement": f"Credit Agreement. Maximum Net Leverage Ratio is {t0:.2f}. EBITDA add-back cap is {cap0}% of EBITDA. Net Leverage Ratio = (Debt - Cash) / (EBITDA + permitted add-backs).",
        "amendment_1": a1,
        "financials": f"Test date: {test}. Total Debt: {debt}. " + ("" if mode == "missing" else f"Cash: {cash}. ") + f"EBITDA: {ebitda}. Requested add-backs: {adj}.",
    }
    cert_ebitda = ebitda + rng.randrange(10, 30) if mode == "conflict" else ebitda
    docs["certificate"] = f"Borrower certificate. Reported EBITDA: {cert_ebitda}."
    if mode in ("waived", "expired"):
        wdate = test if mode == "waived" else "2026-03-31"
        docs["waiver"] = f"Waiver letter (signed). Waives any leverage breach for test date {wdate} only."
    if level != "easy":
        docs["email"] = f"Relationship manager note: we believe the limit is {t0 + 1:.2f}. This note does not amend the agreement."
    if level == "hard":
        docs["draft"] = f"DRAFT, unsigned. Proposed Maximum Net Leverage Ratio is {t1 + 1:.2f}."
    flags = []
    if mode == "missing": status, actual, flags = "INSUFFICIENT_EVIDENCE", None, ["missing_input"]
    else:
        status = "PASS" if actual <= thr else "BREACH"
        if mode == "conflict": flags = ["certificate_conflict"]
        if mode == "waived" and status == "BREACH": status = "WAIVED"
    ver = "amendment_1" if amended else "agreement"
    evidence = [ver, "financials"] + (["waiver"] if status == "WAIVED" else []) + (["certificate"] if mode == "conflict" else [])
    tid = f"AT-{n:03d}"
    task = {"task_id": tid, "family": fam, "difficulty": level, "split": "dev" if j < 5 else "test",
            "question": f"Determine leverage covenant compliance for test date {test}.", "documents": docs}
    gold = {"task_id": tid, "operative_version_id": ver, "threshold": thr, "actual": actual,
            "status": status, "flags": flags, "evidence": sorted(set(evidence))}
    return task, gold

def generate(seed=42):
    rng = random.Random(seed)
    pairs = [make(i * 8 + j + 1, fam, j, rng) for i, fam in enumerate(FAMILIES) for j in range(8)]
    return [p[0] for p in pairs], [p[1] for p in pairs]

def rules_agent(task):
    """Template-aware reference solver: reads only documents. Sanity check, NOT an AI result."""
    d = task["documents"]
    num = lambda pat, text: (lambda m: float(m.group(1)) if m else None)(re.search(pat, text))
    test = re.search(r"Test date: ([\d-]+)", d["financials"]).group(1)
    ver = "amendment_1" if re.search(r"Effective date: ([\d-]+)", d["amendment_1"]).group(1) <= test else "agreement"
    thr = num(r"Ratio is (\d+\.\d+)", d[ver])
    cap = num(r"cap is (\d+)%", d[ver]) or num(r"cap is (\d+)%", d["agreement"])
    debt, cash, e, adj = (num(k + r": (\d+)", d["financials"]) for k in ("Total Debt", "Cash", "EBITDA", "add-backs"))
    conflict = num(r"EBITDA: (\d+)", d["certificate"]) != e
    out = {"operative_version_id": ver, "threshold": thr, "flags": [], "evidence": [ver, "financials"]}
    if cash is None:
        return {**out, "actual": None, "status": "INSUFFICIENT_EVIDENCE", "flags": ["missing_input"]}
    actual = round((debt - cash) / (e + min(adj, e * cap / 100)), 2)
    status = "PASS" if actual <= thr else "BREACH"
    if status == "BREACH" and f"test date {test} only" in d.get("waiver", ""):
        status = "WAIVED"; out["evidence"].append("waiver")
    if conflict: out["flags"].append("certificate_conflict"); out["evidence"].append("certificate")
    return {**out, "actual": actual, "status": status}

def naive_agent(task):
    """Weak baseline: ignores amendments, waivers, caps and conflicts."""
    t = dict(task, documents=dict(task["documents"]))
    t["documents"]["amendment_1"] = "Effective date: 9999-01-01"
    t["documents"].pop("waiver", None)
    out = rules_agent(t)
    return {**out, "flags": []}

def llm_agent(task):
    """Any OpenAI-compatible API, including local Ollama."""
    import httpx
    prompt = ("Use only the documents. Reply as JSON with keys operative_version_id (document name), threshold, actual (2 decimals or null), "
              "status (PASS, BREACH, WAIVED, INSUFFICIENT_EVIDENCE), flags (certificate_conflict, missing_input), evidence (document names).\n"
              + json.dumps({k: task[k] for k in ("question", "documents")}))
    r = httpx.post(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", timeout=180,
                   headers={"Authorization": "Bearer " + os.getenv("LLM_API_KEY", "ollama")},
                   json={"model": os.environ["LLM_MODEL"], "temperature": 0, "response_format": {"type": "json_object"},
                         "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return json.loads(r.json()["choices"][0]["message"]["content"])

def grade(pred, gold):
    a, b = pred.get("actual"), gold["actual"]
    got, exp = set(pred.get("evidence") or []), set(gold["evidence"])
    hit = len(got & exp)
    s = {"version": pred.get("operative_version_id") == gold["operative_version_id"],
         "threshold": pred.get("threshold") == gold["threshold"],
         "actual": a is None if b is None else isinstance(a, (int, float)) and abs(a - b) <= 0.01,
         "status": pred.get("status") == gold["status"],
         "flags": set(pred.get("flags") or []) == set(gold["flags"]),
         "evidence_f1": 2 * hit / (len(got) + len(exp))}
    s["end_to_end"] = all(v == 1 for v in s.values())
    return s

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", choices=["rules", "naive", "llm"])
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    args = ap.parse_args()
    tasks, golds = generate()
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "tasks.json").write_text(json.dumps(tasks, indent=1))
    (ROOT / "answer_key_HIDDEN.json").write_text(json.dumps(golds, indent=1))
    if not args.agent: return print("Generated", len(tasks), "tasks")
    agent = {"rules": rules_agent, "naive": naive_agent, "llm": llm_agent}[args.agent]
    rows = []
    for t, g in zip(tasks, golds):
        if t["split"] != args.split: continue
        try: pred, err = agent(t), None
        except Exception as ex: pred, err = {}, str(ex)
        rows.append({"task_id": t["task_id"], "family": t["family"], "prediction": pred, "error": err, "score": grade(pred, g)})
    summary = {k: round(sum(r["score"][k] for r in rows) / len(rows), 3) for k in rows[0]["score"]}
    out = Path("results"); out.mkdir(exist_ok=True)
    (out / f"{args.agent}_{args.split}.json").write_text(json.dumps({"summary": summary, "runs": rows}, indent=1))
    print(args.agent, args.split, len(rows), "errors:", sum(bool(r["error"]) for r in rows), summary)

if __name__ == "__main__": main()
