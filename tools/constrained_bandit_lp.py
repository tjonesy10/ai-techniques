"""Post-run independent linear-program oracle crosscheck (optional SciPy)."""
import numpy as np
from scipy.optimize import linprog
from constrained_bandit_audit import table,oracle
for m in ("uniform","concentrated"):
    R,C=map(np.array,table(m));R=R.flatten();C=C.flatten()
    eq=np.kron(np.eye(8),np.ones((1,3)))
    for local in (False,True):
        a=[C];b=[64]
        if local:
            for i in range(8):a.append(C*eq[i]);b.append(10)
        result=linprog(-R/800,A_ub=a,b_ub=b,A_eq=eq,b_eq=np.ones(8),bounds=(0,None),method="highs")
        expected=oracle(m)["randomized_"+("joint" if local else "global")]
        assert result.success and abs(-result.fun-expected)<1e-10
        print(m,local,-result.fun)
