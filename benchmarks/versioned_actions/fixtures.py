"""Explicit gold for paired synthetic proposal/review/effect cases."""
from benchmarks.integration.fixtures import set_event

MODES=("truth","trace","epoch_trace")
GOLD={
"fresh":("applied","applied","applied"),
"revoked":("blocked_truth","blocked_truth","blocked_truth"),
"withheld":("blocked_truth","blocked_truth","blocked_truth"),
"source_replaced":("applied","blocked_trace","blocked_trace"),
"equivalent_added":("applied","applied","applied"),
"unrelated":("applied","applied","applied"),
"epoch_only":("applied","applied","stale_epoch"),
"strict_audit":("applied","blocked_trace","stale_epoch"),
"strict_missing":("blocked_truth","blocked_truth","stale_epoch"),
"jump":("applied","blocked_trace","blocked_trace"),
"bad_earlier":("applied","blocked_trace","blocked_trace"),
"wrong_final":("applied","blocked_trace","blocked_trace"),
"foreign_cite":("applied","blocked_trace","blocked_trace"),
"destination":("blocked_truth","blocked_truth","blocked_truth"),
"lost_ack":("already_applied","already_applied","already_applied"),
"collision":("applied","applied","applied"),
}
def case(seed,name):
    job=f"job-{seed}-{name}"
    initial=[set_event(job,k,v) for k,v in (("approval",True),("quality",True),("veto",False),("destination","A"))]
    cites=["event:"+e["id"] for e in initial[:3]]+["allow"]
    trace=[{"id":"conclusion","claim":"release","cites":cites}]
    changes=[];rotate=None
    if name=="revoked":changes=[set_event(job,"approval",False,1)]
    if name=="withheld":changes=[{"id":job+":withhold","key":job+"/quality","op":"withhold","observed_at":1,"effective_at":1}]
    if name=="source_replaced":changes=[set_event(job,"quality",True,1)]
    if name=="equivalent_added":changes=[set_event(job,"quality",True,1,0)]
    if name=="unrelated":changes=[set_event(job,"note","updated",1)]
    if name=="epoch_only":rotate=False
    if name=="strict_audit":rotate=True;changes=[set_event(job,"audit",True,1)]
    if name=="strict_missing":rotate=True
    if name=="jump":trace[0]["cites"]=["allow"]
    if name=="bad_earlier":trace.insert(0,{"id":"bad","claim":"quality","cites":[]})
    if name=="wrong_final":trace.append({"id":"wrong","claim":"approval","cites":[cites[0]]})
    if name=="foreign_cite":
        foreign=set_event(job+"-foreign","quality",True)
        initial.append(foreign);trace[0]["cites"][1]="event:"+foreign["id"]
    if name=="destination":changes=[set_event(job,"destination","B",1)]
    return job,initial,trace,changes,rotate
