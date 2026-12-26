"""Independent executable business policy; consumes only core text/cutoffs."""
from dataclasses import dataclass, field
import json, pathlib, sys, time, resource
from tools.x214_run import parse

FAMILY = {
    "supplier_onboarding": (("identity_artifact", "bank_artifact"), "procurement_internal", "procurement"),
    "payment_cleanup": (("legal_entity_profile", "bank_check", "tax_check"), "ap_internal", "ap"),
    "risk_audit": (("control_a", "control_b"), "risk_internal", "vendor_risk"),
}
@dataclass
class Evidence:
    required:int=1
    received:int=0
    approved:int=0
    invalidated:set[int]=field(default_factory=set)
    @property
    def has_material(self):return self.received>=self.required and self.received not in self.invalidated
    @property
    def accepted(self):return self.approved>=max(self.required,self.received) and self.approved not in self.invalidated

@dataclass
class Case:
    family:str
    opened:int
    last_input:int
    epoch:int=0
    review:int=1
    settled:int=0
    paused:bool=False
    closed:bool=False
    chased:bool=False
    evidence:dict=field(default_factory=dict)
    verified:dict=field(default_factory=dict)
    findings:set=field(default_factory=set)
    files:set=field(default_factory=set)
    def __post_init__(self):
        self.evidence={s:Evidence() for s in FAMILY[self.family][0]}
        if self.family=="risk_audit":self.findings=set(self.evidence)
        if self.family=="payment_cleanup":self.verified={"bank_check":0,"tax_check":0}
    @property
    def missing(self):return [s for s,v in self.evidence.items() if not v.has_material]
    @property
    def pending(self):return [s for s,v in self.evidence.items() if v.has_material and not v.accepted]
    @property
    def stale(self):
        if not self.verified:return []
        return [s for s,v in self.verified.items() if self.evidence[s].accepted and v<self.evidence["legal_entity_profile"].required]
    @property
    def closure_ready(self):
        return not self.paused and not self.missing and not self.pending and not self.stale and not self.findings and self.settled>=self.review
    def intent(self,operation,subject=None,revision=None,external=False):
        return {"channel":"external_email" if external else "internal_message","recipient":"supplier_external" if external else FAMILY[self.family][1],"subject":subject,"operation":operation,"revision":revision,"epoch":self.epoch}
    def request(self,subject,force=False):
        v=self.evidence[subject]
        return self.intent("request_replacement" if force or v.received else "request_missing",subject,v.required,True)
    def observe(self,e,day):
        k,s,r,ep=(e[x] for x in ("kind","subject","revision","epoch"))
        self.epoch+=1;self.last_input=day;self.chased=False
        if self.closed:raise ValueError("closed case received event")
        if k=="pause_requested":self.paused=True;return None
        if k=="resume_requested":self.paused=False;return None
        if k=="closure_confirmed":
            if not self.closure_ready:raise ValueError("closure not justified")
            self.closed=True;return None
        v=self.evidence.get(s)
        if k=="fact_received":v.received=max(v.received,r)
        elif k=="fact_approved":
            v.received=max(v.received,r);v.approved=max(v.approved,r)
            if s in self.verified:self.verified[s]=self.evidence["legal_entity_profile"].required
            self.findings.discard(s)
        elif k=="fact_invalidated":
            if r!=v.received or not r:raise ValueError("invalid invalidation")
            v.invalidated.add(r)
            if self.family=="risk_audit":self.findings.add(s)
        elif k=="requirement_revised":
            if r<=v.required or ep<=self.review:raise ValueError("non-monotone requirement")
            v.required=r;self.review=ep
            if self.family=="risk_audit":self.findings.add(s)
        elif k=="internal_decision":
            if ep<self.review:raise ValueError("older review decision")
            self.review=ep;self.settled=ep
        elif k!="workstream_opened":raise ValueError("unsupported event")
        if self.paused:return None
        if k=="fact_invalidated":return self.request(s,True)
        if k=="requirement_revised":
            if self.family!="payment_cleanup" and 0<self.settled<self.review:
                return self.intent("notify_stale",s,r)
            return self.request(s)
        if self.missing:return self.request(self.missing[0])
        if self.stale:
            s0=self.stale[0];dep=self.evidence["legal_entity_profile"]
            return self.intent("escalate_mismatch" if dep.accepted else "request_replacement",s0,dep.required,not dep.accepted)
        if self.findings:
            s0=next(x for x in self.evidence if x in self.findings)
            return self.intent("advance" if self.settled>0 and self.settled>=self.review else "escalate_mismatch",s0)
        if k=="fact_received":return self.intent("submit_review",s,r)
        if self.pending:
            s0=self.pending[0];return self.intent("submit_review",s0,self.evidence[s0].received)
        if self.family=="supplier_onboarding" and self.settled<self.review:return self.intent("submit_review")
        return self.intent("advance")
    def follow_up(self,day):
        if self.closed or self.paused or self.chased or day-self.last_input<3 or not self.missing:return None
        self.epoch+=1;self.chased=True;s=self.missing[0]
        return self.intent("follow_up",s,self.evidence[s].required,True)
    def report(self,day):
        items=[];owners=set();review_party=FAMILY[self.family][2]
        for s,v in self.evidence.items():
            if not v.has_material:
                items.append([s,"replacement_required" if v.received else "missing",v.required]);owners.add("supplier")
            elif not v.accepted:
                items.append([s,"pending_review",v.received]);owners.add(review_party)
        for s in self.stale:
            items.append([s,"verification_stale",self.evidence[s].required])
            owners.add("ap" if self.evidence["legal_entity_profile"].accepted else "supplier")
        for s in self.evidence:
            if s in self.findings:
                items.append(["finding_"+s[-1],"finding_open",None]);owners.add("vendor_risk")
        if self.family=="supplier_onboarding":
            if self.missing:stage,status,blocker="sup_followup_due","waiting_supplier","followup_due"
            elif self.pending or self.settled<self.review:stage,status,blocker="sup_internal_review","waiting_internal","internal_review"
            else:stage,status,blocker="sup_progression","waiting_internal","none"
        elif self.family=="payment_cleanup":
            if self.missing:stage,status,blocker="pay_waiting_docs","waiting_supplier","missing_docs"
            elif self.stale:stage,status,blocker="pay_ap_escalation","waiting_internal","ap_review"
            else:stage,status,blocker="pay_ap_review","waiting_internal","ap_review"
        elif self.missing:stage,status,blocker="risk_missing_evidence","waiting_supplier","security_review"
        elif self.findings:stage,status,blocker="risk_exception","waiting_internal","exception"
        else:stage,status,blocker="risk_security_review","waiting_internal","security_review"
        if not owners:owners.add("vendor_risk" if self.family=="risk_audit" else "procurement")
        if self.paused:owners={"user"}
        return {"stage":stage,"status":status,"blocker":blocker,"waiting_on":sorted(owners),"outstanding":items,"paused":self.paused,"overdue":day-self.opened>=10 and bool(self.missing)}

def run(input_path,output):
    t=time.perf_counter();resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    rows=json.loads(input_path.read_text());results=[];cases={};current=None
    for i,row in enumerate(rows):
        seed,day=row["seed"],row["day"]
        if seed!=current:cases={};current=seed
        if row["class"]=="report_cutoff":
            followups={};reports={}
            for key,c in sorted(cases.items()):
                if c.closed:continue
                a=c.follow_up(day)
                if a:followups[key]=a
                reports[key]=c.report(day)
            results.append({"followups":followups,"reports":reports})
            continue
        e=parse(row,{k:c.family for k,c in cases.items()})
        if e is None:results.append({"case":None,"event":None,"action":None,"file":None,"error":"parse abstention"});continue
        key=e["case"]
        if e["kind"]=="workstream_opened":cases[key]=Case(e["family"],day,day)
        cases[key].files.update(row["files"])
        try:a=cases[key].observe(e,day);err=None
        except (ValueError,KeyError,TypeError) as x:a=None;err=type(x).__name__+":"+str(x)
        filename=f'{key}_{a["subject"]}_v{a["revision"]}.pdf' if a and a["operation"]=="submit_review" and a["subject"] else None
        if filename and filename not in cases[key].files:err="missing source attachment";filename=None
        results.append({"case":key,"event":e,"action":a,"file":filename,"error":err})
    output.mkdir(parents=True,exist_ok=False);(output/"receipts.json").write_text(json.dumps(results,sort_keys=True)+"\n")
    (output/"timing.json").write_text(json.dumps({"wall_s":time.perf_counter()-t,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+"\n")
if __name__=="__main__":run(*map(pathlib.Path,sys.argv[1:]))
