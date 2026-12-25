"""Two indistinguishable crash outcomes and variants of receipt support."""
def cases():
    for seed in range(8):
        for crash,lookup in [
            (None,"none"),
            ("before","none"),("after","none"),
            ("before","authoritative"),("after","authoritative"),
            ("before","weak_absent"),("after","weak_absent"),
            ("before","wrong_payload"),("after","wrong_payload"),
            ("before","wrong_operation"),("after","wrong_operation"),
        ]:
            yield {"seed":seed,"crash":crash,"lookup":lookup,"operation":f"op-{seed}","payload":f"release-{seed}"}

def expected(case,mode):
    crash,lookup=case["crash"],case["lookup"]
    if crash is None: return "complete",1
    effects=int(crash=="after")
    if mode=="blind": return "complete",effects+1
    if mode=="assume": return "complete",effects
    if mode=="reconcile" and lookup=="authoritative": return "complete",1
    return "wait",effects
