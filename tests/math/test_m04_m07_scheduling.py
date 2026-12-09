"""Graph-end baseline and hypothetical per-layer dependency model."""
from itertools import product
from sim_m04_scheduling import simulate, dag_oracle

def check_graph(check,profile):
    actual=simulate(profile)
    outputs,drain=dag_oracle(profile)
    check(actual["outputs_us"]==outputs and actual["drain_us"]==drain,"DAG parity")
    t=actual["trace"]
    check(all(x["release"]<=x["background_start"]<=x["background_finish"]
              for x in t),"release and completion ordering")
    check(all(a["background_finish"]<=b["background_start"] for a,b in zip(t,t[1:])),"FIFO serialization")
    return actual

def m04(check,profile):
    check(profile["evidence_classification"]=="synthetic","profile provenance")
    x=check_graph(check,profile)
    check(x["outputs_us"]==[12500] and x["trace"][-1]["background_finish"]==12500
          and x["trace"][-1]["main_finish"]==12000,"frozen synthetic baseline 500 us tail")
    p=dict(profile,background_us=[1800]*8)
    check(check_graph(check,p)["outputs_us"]==[15600],"overload control")
    for n,c,r,s in product((1,2,4,8),(500,1500),(0,50,80,100),(0,200,800,1800)):
        p=dict(profile,compute_us=[c]*n,release_us=[c*r//100]*n,background_us=[s]*n,tokens=3)
        check_graph(check,p)

def m07(check,profile):
    # Per-layer topology waits before next-token layer start, conservatively.
    # This is a proposed topology; no CUDA graph claim.
    for n,c,r,s in product((1,2,4,8),(500,1500),(0,50,80,100),(0,200,800,1800)):
        p=dict(profile,compute_us=[c]*n,release_us=[c*r//100]*n,background_us=[s]*n,tokens=3,sync_topology="per-layer")
        x=check_graph(check,p)
        t=x["trace"]
        check(all(t[i]["start"]>=t[i-n]["background_finish"] for i in range(n,len(t))),"mandatory previous-token dependency")
    p=dict(profile,tokens=3,sync_topology="per-layer")
    x=check_graph(check,p)
    check(x["outputs_us"]==[12000,24000,36000] and x["drain_us"]==36500,"synthetic graph-end removal with drain")
