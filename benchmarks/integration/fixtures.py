"""Authored workflow scenarios; eight correlated job-ID variants."""
def set_event(job,field,value,n=0,effective=None):
    return {"id":f"{job}:{field}:{n}","key":f"{job}/{field}","op":"set","value":value,
            "observed_at":n,"effective_at":n if effective is None else effective}

def cases():
    for seed in range(8):
        for name,mutation,bound,current in [
            ("fresh",None,"applied","applied"),
            ("revoke",("approval",False),"stale","blocked"),
            ("failed_quality",("quality",False),"stale","blocked"),
            ("veto",("veto",True),"stale","blocked"),
            ("corrected_destination",("destination","B"),"stale","blocked"),
            ("same_value_new_source",("quality",True),"stale","applied"),
            ("conflicting_quality","conflict","stale","blocked"),
            ("retracted_approval","retract","stale","blocked"),
            ("withheld_approval","withhold","stale","blocked"),
            ("unrelated","unrelated","applied","applied"),
            ("lost_ack","crash","already_applied","already_applied"),
            ("tampered_certificate","tamper","blocked","applied"),
        ]:
            job=f"job-{seed}-{name}"
            events=[set_event(job,"approval",True),set_event(job,"quality",True),
                    set_event(job,"veto",False),set_event(job,"destination","A")]
            update=[]
            if isinstance(mutation,tuple):
                update=[set_event(job,*mutation,1)]
            elif mutation=="conflict":
                update=[set_event(job,"quality",False,1,0)]
            elif mutation in ("retract","withhold"):
                record={"id":f"{job}:withdrawal","key":f"{job}/approval","op":mutation,"observed_at":1,"effective_at":1}
                if mutation=="retract": record["target"]=events[0]["id"]
                update=[record]
            elif mutation=="unrelated":
                update=[set_event(job+"-different","approval",False,1)]
            yield {"name":name,"seed":seed,"job":job,"events":events,"update":update,
                   "mutation":mutation,"expected":{"bound":bound,"current":current,"cached":"already_applied" if mutation=="crash" else "applied"}}
