"""Independent finite-domain checks; no GPU or storage timing claims."""
from fractions import Fraction
from itertools import combinations
from math import gcd, comb
import random
from kv_geometry import pages, expected_pages, geometry, record_segments, plan, expected_separate

DIMS=(64,128,192,256,320,512)
LAYOUTS=("combined-aligned","combined-packed","split-separate","split-interleaved","split-aligned")

def oracle_pages(offset,size,page):
    return {byte//page for byte in range(offset,offset+size)}

def phase_oracle(size,page,run):
    # Generate phases without gcd; use interval overlap, not page-floor formula.
    phases=set()
    off=0
    while off not in phases:
        phases.add(off)
        off=(off+size)%page
    total=0
    for start in phases:
        stop=start+size*run
        total+=sum(start<(j+1)*page and j*page<stop
                   for j in range((stop+page-1)//page))
    return Fraction(total,len(phases))

def m01(check):
    for p in range(1,17):
        for s in range(1,4*p+1):
            for o in range(p):
                check(pages(o,s,p)==oracle_pages(o,s,p),"byte coverage")
            for run in (1,2,3,5):
                check(expected_pages(s,p,run)==phase_oracle(s,p,run),"phase mean")
    for q in (4,8):
        for d in DIMS:
            h,m=geometry(16,d,q)
            check(m==128 and h==16*d*q//8,"source geometry")
            for s in (h,2*h,2*h+m,m):
                for run in (1,4,16,64):
                    check(expected_pages(s,4096,run)==phase_oracle(s,4096,run),"actual geometry phase mean")
    check(pages(0,0)==set(),"empty interval")
    check(pages(4095,2)=={0,1},"boundary control")
    for args in ((-1,1,4096),(0,-1,4096),(0,1,0)):
        try:
            pages(*args)
        except ValueError:
            check(True,"invalid interval rejected")
        else:
            check(False,"invalid interval accepted")

def m02(check):
    # Independent address planner vs pair-count identity; every subset of 16.
    n=16; h=2048; m=128
    for mask in range(1<<n):
        a=[b for b in range(n) if mask & (1<<b)]
        separate=plan("split-separate",a,n,h,m)
        interleaved=plan("split-interleaved",a,n,h,m)
        pairs=len({b//2 for b in a})
        check(len(separate)==2*pairs and len(interleaved)==len(a)
              and len(a)<=len(separate)<=2*len(a),"cold-page dominance")
    # Exact finite combinations independent of the closed form.
    for n in (2,4,8,12):
        for k in range(n+1):
            s=sum(len(plan("split-separate",a,n,h,m)) for a in combinations(range(n),k))
            check(Fraction(s,comb(n,k))==expected_separate(n,k),"uniform pair expectation")
    rng=random.Random(20261209)
    for _ in range(512):
        n=rng.choice((64,512,2048)); k=rng.randrange(min(64,n)+1)
        a=rng.sample(range(n),k)
        check(len(plan("split-interleaved",a,n,h,m))<=len(plan("split-separate",a,n,h,m)),"seeded large domain")
    # Cached-page counterexample deliberately violates cold-page premise.
    a=[0]; n=16
    cached=plan("split-separate",a,n,h,m)
    check(not plan("split-separate",a,n,h,m,cached=cached)
          and len(plan("split-interleaved",a,n,h,m))==1,"cache counterexample")
    # Byte reconstruction of every source geometry/layout, with untouched RAM scales.
    # Independent byte-level oracle checks both coverage and nonoverlap.
    for q in (4,8):
        for d in DIMS:
            h,m=geometry(16,d,q); n=9
            payload=[(rng.randbytes(h),rng.randbytes(h),rng.randbytes(m)) for _ in range(n)]
            selected=[0,2,3,8]
            for layout in LAYOUTS:
                records=[record_segments(layout,i,n,h,m) for i in range(n)]
                length=max(o+s for record in records for o,s in record)
                store=bytearray(length); occupied=set()
                for record,values in zip(records,payload):
                    for (o,s),data in zip(record,values):
                        byte_set=set(range(o,o+s))
                        check(not occupied & byte_set,"nonoverlapping record bytes")
                        occupied.update(byte_set)
                        check(len(data)==s,"segment length")
                        store[o:o+s]=data
                selected_pages=plan(layout,selected,n,h,m)
                independent=set()
                for i in selected:
                    for o,s in records[i]:
                        independent.update(oracle_pages(o,s,4096))
                check(selected_pages==independent,"exact page union")
                # Copy only admitted pages; no fallback to unrequested store data.
                cache={j:bytes(store[j*4096:(j+1)*4096]) for j in selected_pages}
                for i in selected:
                    actual=[]
                    for o,s in records[i]:
                        actual.append(bytes(cache[b//4096][b%4096] for b in range(o,o+s)))
                    if layout.startswith("split"):
                        actual.append(payload[i][2])
                    check(tuple(actual)==payload[i],"reconstruction byte equality")
