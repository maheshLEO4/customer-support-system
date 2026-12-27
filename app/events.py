"""In-memory agent log for the admin console (resets on restart)."""
import itertools, time, logging
from collections import deque
LOG = deque(maxlen=500); _n = itertools.count(1)

def add(cid, agent, detail):
    LOG.append({"n": next(_n), "t": time.time(), "cid": cid, "agent": agent, "detail": detail})
    logging.getLogger("support").info("%s %s %s", cid[:8], agent, detail)

def describe(name, s):
    t = s.get("triage_result", {})
    return {"triage": f"{t.get('department')}, {t.get('priority', 'Medium')} priority",
            "context": f"FAQ matches: {s.get('faq_matches') or 'none'}",
            "resolution": f"Decision: {s.get('resolution_result')}",
            "response": "Reply drafted", "qa": f"Check: {s.get('qa_result')} {s.get('qa_reason', '')}",
            "route": f"Outcome: {s.get('execution_status')}"}.get(name, "")
