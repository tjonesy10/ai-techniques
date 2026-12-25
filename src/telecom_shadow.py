"""Isolated deterministic state-machine shadow; transactions are atomic by construction."""
MODES=("fresh","global_cas","scope_cas","scope_receipt","setter","setter_receipt")
class Device:
    def __init__(self):
        self.on=False;self.rev=0;self.world=0;self.override=False;self.receipts={};self.log=[]
    def read(self):
        self.log.append({"kind":"read","on":self.on,"rev":self.rev,"world":self.world})
        return self.on,self.rev,self.world
    def user(self,on,override=False):
        before=self.on
        self.on=on
        if before!=on:self.rev+=1;self.world+=1
        self.override=override
        self.log.append({"kind":"user","before":before,"after":on,"override":override,"rev":self.rev,"world":self.world})
    def unrelated(self):
        self.world+=1;self.log.append({"kind":"unrelated","rev":self.rev,"world":self.world})
    def dispatch(self,mode,key,snapshot,drop_before=False):
        # Key bound to exact request and expected scope; receipt first.
        binding=(mode,snapshot)
        result=None
        if drop_before:result="lost_before"
        elif mode.endswith("receipt") and key in self.receipts:
            if self.receipts[key][0]!=binding:result="collision"
            else:result="replay_"+self.receipts[key][1]
        elif mode=="global_cas" and snapshot[2]!=self.world or mode in ("scope_cas","scope_receipt") and snapshot[1]!=self.rev:
            result="stale"
        before=self.on
        if result is None:
            self.on=True if mode.startswith("setter") else not self.on
            if before!=self.on:self.rev+=1;self.world+=1
            result="applied" if before!=self.on else "noop"
            if mode.endswith("receipt"):self.receipts[key]=(binding,result)
        self.log.append({"kind":"dispatch","mode":mode,"key":key,"snapshot":list(snapshot),"before":before,"after":self.on,"result":result,"rev":self.rev,"world":self.world})
        return result

def run(mode,scenario):
    d=Device()
    if scenario=="pre_on":d.user(True)
    s=d.read()
    if s[0]:
        return d,"observed_satisfied"
    if scenario=="between_on":d.user(True)
    if scenario=="unrelated":d.unrelated()
    if scenario=="aba":d.user(True);d.user(False)
    lost_before=scenario in ("lost_before","lost_before_user_on")
    lost_after=scenario in ("lost_after","lost_after_override")
    result=d.dispatch(mode,"first",s,drop_before=lost_before)
    if lost_after:
        d.log.append({"kind":"lost_ack","key":"first"})
        if scenario=="lost_after_override":d.user(False,override=True)
    if scenario=="lost_before_user_on":d.user(True)
    if lost_after or lost_before:
        if mode.endswith("receipt"):
            result=d.dispatch(mode,"first",s)
            if result=="stale":return d,"ambiguous_hold"
            return d,result
        s=d.read()
        if s[0]:return d,"observed_satisfied"
        result=d.dispatch(mode,"retry",s)
    elif result=="stale":
        s=d.read()
        if s[0]:return d,"observed_satisfied"
        result=d.dispatch(mode,"second",s)
    # Ordinary corrective reread/repair after wrong toggle.
    if not d.on:
        s=d.read();result=d.dispatch(mode,"repair",s)
    return d,result
