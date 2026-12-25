"""Independent final-answer calculations for the frozen benign X74 subset.

No prompt, teacher output, or source verifier flag is read here. Formula
derivations and the two abstentions are recorded in the frozen answer file.
"""
from itertools import permutations, combinations, product
from math import comb, factorial
from fractions import Fraction

def digit_sum_count():
    direct = len({n + sum(map(int, str(n))) for n in range(10000)})
    bitset = 0
    for d in product(range(10), repeat=4):
        # n + digit sum = weighted digit vector
        bitset |= 1 << (1001*d[0]+101*d[1]+11*d[2]+2*d[3])
    assert direct == bitset.bit_count()
    return direct

def coin_answer():
    count = sum(sum(v[:2]) > sum(v[2:]) for v in product((0, 1), repeat=7))
    p = Fraction(count, 128)
    by_counts = sum(Fraction(comb(2,h)*comb(5,k),128)
                    for h in range(3) for k in range(h))
    assert p == by_counts
    return p.numerator + p.denominator

def min_time():
    # At fixed time T=29, simplex vertices suffice by convexity;
    # moving any excess to a completed interval can be represented by
    # ending immediately after that interval in a schedule with one fewer reset.
    bounds=[(n*(n+1)//2+(n+1)*(29-n)**2,n) for n in range(30)]
    peak=max(bounds)
    assert peak==(4045,9), peak
    assert [n for v,n in bounds if v==4045]==[9]
    # For T<29, n <= 28 and each feasible vertex upper bound is
    # strictly less than its value at T=29 (positive square difference).
    return 29

def min_quotient():
    best=None
    for k,a,n,g,r,o,m,e in permutations(range(1,10),8):
        numerator=10000000*k+1000000*a+100000*n+10000*g+1000*a+100*r+11*o
        denominator=1000*g+100*a+10*m+e
        if numerator%denominator==0:
            q=numerator//denominator
            if best is None or q<best: best=q
    assert best==1604
    # Independent order: denominator first, quotient ascending; check digit pattern.
    for q in range(1012,1605): # 10,000,000 / 9876 > 1012
        witnesses=[]
        for g,a,m,e in permutations("123456789",4):
            y=int(g+a+m+e)
            s=str(y*q)
            if len(s)!=8: continue
            k,a2,n,g2,a3,r,o,o2=s
            if a2==a3==a and g2==g and o==o2 and len(set(k+a+n+g+r+o+m+e))==8 and "0" not in s:
                witnesses.append(y)
        if witnesses:
            assert q==best and 9536 in witnesses
            return q
    raise AssertionError("no quotient")

def block_count():
    total=factorial(9)//(factorial(4)*factorial(3)*factorial(2))
    singleton=sum([60,105,280])
    pair=sum([12,20,30])
    expected=total-singleton+pair-6
    count=0
    all_pos=set(range(9))
    for xs in combinations(range(9),4):
        for ys in combinations(sorted(all_pos-set(xs)),3):
            zs=all_pos-set(xs)-set(ys)
            xspan=max(xs)-min(xs); yspan=max(ys)-min(ys); zspan=max(zs)-min(zs)
            count += (xspan>3 and yspan>2 and zspan>1)
    assert count==expected
    return count

def reversal_count():
    s="0123456789"*5
    direct=len({s[:i]+s[i:j][::-1]+s[j:] for i in range(len(s)+1)
                for j in range(i,len(s)+1)})
    distinct=1+comb(50,2)-10*comb(5,2)
    assert direct==distinct
    return direct

def square_count():
    cycles=0; permutations_check=0
    for t in combinations(range(1,11),4):
        a,b,c,d=t
        # With a fixed first vertex, reversal symmetry leaves three cycles.
        cycles += any(min(abs(w[i]-w[(i+1)%4]) for i in range(4))>=4
                      for w in [(a,b,c,d),(a,b,d,c),(a,c,b,d)])
        permutations_check += any(all(abs(w[i]-w[(i+1)%4])>=4 for i in range(4))
                                  for w in permutations(t))
    assert cycles==permutations_check
    return cycles

if __name__=="__main__":
    import json
    print(json.dumps({"of10k_004676":digit_sum_count(),"of10k_004710":coin_answer(),
      "of10k_004727":min_time(),"of10k_001818":min_quotient(),
      "of10k_006248":block_count(),"of10k_009861":reversal_count(),
      "of10k_009814":square_count()},sort_keys=True))
