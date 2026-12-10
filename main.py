"""Enterprise support-ticket triage agent.

A LangGraph-style multi-step agent graph, written in stdlib-only Python
(no LangGraph dependency, no API keys). The graph is:

    classify -> retrieve (RAG over a local KB) -> draft -> gate
       gate: high confidence  -> auto-resolve (logged)
             low confidence   -> human approval queue (nothing sent)

A deterministic mock stands in where a real LLM API would plug in
(marked LLM_SEAM); swap that function for an OpenAI/Gemini/Claude call
and nothing else changes.

Run:  python3 main.py     # demo on data/tickets.json
      python3 eval.py     # checks and pass/fail report
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
STOP = set("the a an and or of to in on for with is it i my me please".split())

# ---------------------------------------------------------------- LLM seam
def llm_seam(prompt):
    """Deterministic stand-in for an LLM call. Replace with a real
    LLM API call (OpenAI/Gemini/Claude) — same input, same output shape."""
    text = prompt.lower()
    if any(w in text for w in ("invoice", "refund", "charge", "payment")):
        return "billing"
    if any(w in text for w in ("password", "locked", "login", "reset")):
        return "access"
    if any(w in text for w in ("vpn", "network", "disconnect", "dropping")):
        return "network"
    if any(w in text for w in ("dashboard", "data", "refresh", "region")):
        return "data"
    if any(w in text for w in ("add", "group", "erp", "approver", "access")):
        return "access"
    return "general"

# ---------------------------------------------------------------- graph nodes
def classify(ticket):
    """Node 1: intent classification via the LLM seam."""
    return llm_seam(ticket["text"])

def tokenize(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP

def retrieve(ticket, kb, top_n=2):
    """Node 2: RAG — keyword retrieval over the knowledge base.
    Returns [(article, score)] ranked by tag/word overlap."""
    words = tokenize(ticket["text"])
    scored = []
    for art in kb:
        tags = set(t.lower() for t in art["tags"])
        body_words = tokenize(art["title"] + " " + art["body"])
        score = len(words & tags) * 2 + len(words & body_words)
        scored.append((art, score))
    scored.sort(key=lambda p: -p[1])
    return scored[:top_n]

def draft(ticket, intent, articles):
    """Node 3: draft a reply grounded in the retrieved articles."""
    top = articles[0][0] if articles and articles[0][1] > 0 else None
    if top is None:
        return ("Thanks for raising this. I have logged your request and a "
                "support engineer will pick it up."), 0.30
    confidence = 0.85 if articles[0][1] >= 4 else 0.60
    reply = ("Hi — based on our guidance on '%s': %s If this does not fix "
             "it, reply here and we will escalate." % (top["title"], top["body"]))
    return reply, confidence

def gate(ticket, reply, confidence):
    """Node 4: confidence gate. Low confidence -> human approval queue."""
    if confidence >= 0.75:
        return {"status": "auto-resolved", "reply": reply,
                "approved_by": "agent (high confidence)"}
    return {"status": "queued-for-approval", "reply": reply,
            "approved_by": None}

def run_agent(ticket, kb):
    """Run the full graph for one ticket; every step is audit-logged."""
    log = []
    intent = classify(ticket)
    log.append("classify: intent=%s" % intent)
    articles = retrieve(ticket, kb)
    log.append("retrieve: top=%s score=%d"
               % (articles[0][0]["id"], articles[0][1]))
    reply, confidence = draft(ticket, intent, articles)
    log.append("draft: confidence=%.2f" % confidence)
    outcome = gate(ticket, reply, confidence)
    log.append("gate: status=%s" % outcome["status"])
    return {"ticket": ticket["id"], "intent": intent,
            "kb_article": articles[0][0]["id"] if articles[0][1] > 0 else None,
            "confidence": round(confidence, 2),
            "outcome": outcome, "audit_log": log}

def load(name):
    with open(os.path.join(BASE, "data", name)) as f:
        return json.load(f)

def main():
    tickets = load("tickets.json")
    kb = load("kb.json")
    for t in tickets:
        r = run_agent(t, kb)
        print("== %s (%s) -> %s [conf %.2f, kb %s]" % (
            r["ticket"], r["intent"], r["outcome"]["status"],
            r["confidence"], r["kb_article"]))
        print("   reply: %s" % r["outcome"]["reply"][:140])
        for line in r["audit_log"]:
            print("   log: %s" % line)

if __name__ == "__main__":
    main()
