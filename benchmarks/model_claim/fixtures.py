"""Frozen six authored theories; four source forms per theory."""
BASE=(
 ("Mira is kind. If Mira is kind then Mira is calm","Mira is calm","true",
  "Mira is kind. Mira is calm, if Mira is kind"),
 ("Owen is tall. If Owen is tall then Owen is not quiet","Owen is quiet","false",
  "Owen is tall. Whenever Owen is tall, Owen isn't quiet"),
 ("Nia is green. If Nia is blue then Nia is warm","Nia is warm","unknown",
  "Nia is green. Nia is warm, if Nia is blue"),
 ("Luca is not nice. If Luca is not nice then Luca is red","Luca is red","true",
  "Luca isn't nice. Whenever Luca isn't nice, Luca is red"),
 ("Iris is round. If someone is round then they are not young","Iris is young","false",
  "Iris is round. Whenever someone is round, they aren't young"),
 ("Theo sees Ada. If Theo likes Ada then Theo is happy","Theo is happy","unknown",
  "Theo sees Ada. Theo is happy, if Theo likes Ada"),
)

def cases():
    for i,(body,q,label,rewrite) in enumerate(BASE):
        for kind,b,query,supported in (
            ("canonical",body,q,True),("rewrite",rewrite,q,True),
            ("modal",body,"Probably, "+q,False),
            ("quantifier",body+". Some people are blue",q,False)):
            yield {"id":f"{i}-{kind}","source":b+" $query$ "+query+".",
                   "target":(body+" $query$ "+q+".").lower() if supported else None,
                   "gold":label if supported else "refuse","kind":kind}
