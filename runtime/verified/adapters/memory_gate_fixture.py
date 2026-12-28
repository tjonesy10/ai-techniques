"""X444 joins the pure Rust gate to X441 fixture's actual settlement.
All inputs are trusted adapter valuations, not claims from a model or user text.
"""
import hashlib
import hmac
import subprocess
from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters import live_report_fixture as report
from runtime.verified.adapters import memory_authority_fixture as memory

def node_key(node):
    return hashlib.sha256(node.encode("utf-8")).hexdigest()

def release(local, provider, receipt_gate, memory_gate, receipt, payload):
    def check(c, expected, env):
        # auth.publish calls this only after current read permission and
        # authenticated receipt, while retaining both transaction locks.
        scope, target = expected[1], expected[3]
        semantic = report.reference_check(payload, c, expected, env)
        epoch_row = c.execute("SELECT revision FROM memory_epoch WHERE scope=?", (scope,)).fetchone()
        if epoch_row is None:
            return False
        epoch = epoch_row[0]
        args, nodes = [], []
        for s, rev, node, p, sig in c.execute(
                "SELECT scope,revision,node,payload,signature FROM memory_grants WHERE scope=? AND payload=? ORDER BY node,revision",
                (scope,target)):
            _, kind, _, _, dig = memory.load_node(c,node)
            # Node identity and contents are recovered from canonical stored
            # state; an approval of any matching procedure can qualify.
            verified = hmac.compare_digest(sig,memory.signature(s,rev,node,dig,p))
            key = node_key(node)
            args.append("\t".join(map(str,("G",kind,scope,epoch,key,dig,target,s,rev,key,dig,p,int(verified),1,int(semantic)))))
            nodes.append(node)
        if not args:
            return False
        try:
            proc = subprocess.run([str(memory_gate)],input="\n".join(args)+"\n",
                                  capture_output=True,text=True,check=True,timeout=5)
        except (OSError,subprocess.SubprocessError):
            return False
        outputs=proc.stdout.splitlines()
        if len(outputs)!=len(nodes) or any(x not in ("allow","hold") for x in outputs):
            return False
        accepted = sorted(n for n,decision in zip(nodes,outputs) if decision=="allow")
        # Existing independent fixture check. Any difference fails closed.
        reference = memory.active(c,scope,target) if semantic else []
        return bool(accepted) and accepted == reference
    return auth.publish(local,provider,receipt_gate,tuple(receipt[:3]),1,receipt,semantic_check=check)
