# Enterprise Support-Ticket Triage Agent

Built by Amit Sahu (Bengaluru, India — available full-time now, on-site in India) as a working example of a production-style generative AI support agent.

## The problem
A Generative AI Analyst builds AI agents with LangGraph, LangChain and Python on cloud AI platforms, for enterprise clients. Support teams get the same tickets again and again — invoice errors, password lockouts, VPN drops — and every one of them needs the same three things: classify it, find the right guidance, and act only when confident enough. A demo that auto-answers everything is not the job; a workflow that knows when to ask a human is.

## What this does
A LangGraph-style multi-step agent graph, implemented in stdlib-only Python (no LangGraph dependency, no API keys needed). The graph is:

```
classify → retrieve (RAG over a local knowledge base) → draft → gate
   gate: high confidence → auto-resolve (logged)
         low confidence  → human approval queue (nothing sent)
```

- **Classify:** intent classification (billing / access / network / data / general).
- **Retrieve:** keyword RAG over 6 knowledge-base articles — the reply is grounded in the retrieved article, never free-written.
- **Draft:** a reply that quotes the KB guidance, with a confidence score.
- **Gate:** below 0.75 confidence the ticket goes to a human approval queue instead of auto-resolving.
- **Audit log:** every graph node logs its decision, so any resolution can be traced.

A deterministic mock stands in where a real LLM API would plug in (marked `LLM_SEAM` in the code); swap that function for an OpenAI/Gemini/Claude call and nothing else changes. To run it against LangGraph/LangChain for real, each node maps 1:1 to a LangGraph node.

## Run it
```bash
python3 main.py        # demo on the sample tickets in data/
python3 eval.py        # runs the checks and prints a pass/fail report
```

Eval checks (19): intent classification on a 6-ticket gold set, RAG retrieval returning the right article first, the confidence gate queuing an unknown topic for approval instead of auto-resolving it, replies citing the KB guidance, and a complete 4-node audit log.

## How it maps to a Generative AI Analyst role
| Posting requirement | Where it is shown here |
|---|---|
| Build AI agents with LangGraph, LangChain, Python | Graph of classify → retrieve → draft → gate; each node maps to a LangGraph node |
| Hands-on AI/ML or LLM project experience | Working agent + eval harness, not a notebook |
| Data collection/preprocessing for training, evaluation, deployment | Ticket + KB datasets, eval harness with gold sets |
| Optimise and fine-tune models for performance and reliability | Confidence gate + evals that measure retrieval and routing accuracy |

## Push it to GitHub
```bash
cd enterprise-support-triage-agent
git init
git add .
git commit -m "Initial commit: Enterprise Support-Ticket Triage Agent"
git branch -M main
git remote add origin https://github.com/zach-1o/enterprise-support-triage-agent.git
git push -u origin main
```
Repo name: `enterprise-support-triage-agent` — create it on github.com/zach-1o first (empty repo, no README).
