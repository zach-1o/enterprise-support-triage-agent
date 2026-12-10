"""Eval harness for the ticket-triage agent.

Checks the graph end to end on gold cases: intent, retrieval, the
confidence gate, and the audit trail. Prints PASS/FAIL per check and
exits non-zero if anything fails.
"""
import sys

from main import classify, draft, gate, load, retrieve, run_agent

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, ok, detail))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name,
                        ("— " + detail) if detail else ""))


def main():
    kb = load("kb.json")
    tickets = {t["id"]: t for t in load("tickets.json")}

    # 1. Intent classification on the gold set.
    gold_intent = {"T-101": "billing", "T-102": "access", "T-103": "network",
                   "T-104": "access", "T-105": "billing", "T-106": "data"}
    for tid, want in gold_intent.items():
        got = classify(tickets[tid])
        check("intent %s == %s" % (tid, want), got == want, "got %s" % got)

    # 2. RAG retrieval returns the right article first.
    gold_kb = {"T-101": "KB-01", "T-102": "KB-02", "T-103": "KB-03",
               "T-104": "KB-04", "T-105": "KB-05", "T-106": "KB-06"}
    for tid, want in gold_kb.items():
        top = retrieve(tickets[tid], kb)[0]
        check("retrieve %s -> %s" % (tid, want),
              top[0]["id"] == want, "got %s (score %d)" % (top[0]["id"], top[1]))

    # 3. Confidence gate: a ticket with no matching KB article must NOT
    #    auto-resolve — it goes to the human approval queue.
    mystery = {"id": "T-999", "channel": "email",
               "text": "The office coffee machine is leaking on the third floor."}
    r = run_agent(mystery, kb)
    check("unknown topic queued for approval",
          r["outcome"]["status"] == "queued-for-approval",
          "got %s" % r["outcome"]["status"])
    check("unknown topic never auto-approved",
          r["outcome"]["approved_by"] is None)

    # 4. A clear, well-grounded ticket auto-resolves with a KB citation.
    r = run_agent(tickets["T-102"], kb)
    check("clear ticket auto-resolves",
          r["outcome"]["status"] == "auto-resolved")
    check("reply cites the KB guidance",
          "Password reset" in r["outcome"]["reply"])

    # 5. Every run produces a full audit log (one entry per graph node).
    r = run_agent(tickets["T-105"], kb)
    check("audit log covers all 4 nodes", len(r["audit_log"]) == 4,
          "%d entries" % len(r["audit_log"]))
    check("audit log records the gate decision",
          any(l.startswith("gate:") for l in r["audit_log"]))

    # 6. Drafts are grounded: the reply quotes the retrieved article.
    r = run_agent(tickets["T-103"], kb)
    check("draft grounded in retrieved article",
          r["kb_article"] == "KB-03"
          and "VPN" in r["outcome"]["reply"])

    failed = [c for c in CHECKS if not c[1]]
    print("\n%d/%d checks passed." % (len(CHECKS) - len(failed), len(CHECKS)))
    if failed:
        print("FAILED: %s" % ", ".join(c[0] for c in failed))
        sys.exit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
