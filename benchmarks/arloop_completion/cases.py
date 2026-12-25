"""Fresh arithmetic completion cases; two fixed base-model formats."""
EXPRESSIONS=[
 ("a01","4 + 3",7),("a02","8 - 6",2),
 ("a03","2 * 4",8),("a04","9 - 4",5),
 ("b01","1 + 2 * 4",9),("b02","8 - 3 * 2",2),
 ("b03","6 - 2 + 3",7),("b04","2 * 4 - 3",5),
 ("c01","2 * (4 - 1) + 3",9),("c02","7 - (2 + 2) + 1",4),
 ("c03","(8 - 5) * 2 - 3",3),("c04","(3 + 2) * 2 - 4",6)]
DEMONSTRATIONS="3 + 1 = 4\n6 - 3 = 3\n2 * 3 = 6\n"
CASES=[(cid,expr+" = ",DEMONSTRATIONS+expr+" = ",gold) for cid,expr,gold in EXPRESSIONS]
def prompt(text):return text
