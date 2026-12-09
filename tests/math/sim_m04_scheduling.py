"""Synthetic integer-us single FIFO model, not a CUDA or NVMe emulator."""
def validate(profile):
    c,r,s=(profile[k] for k in ("compute_us","release_us","background_us"))
    t=profile["tokens"]
    if not isinstance(t,int) or t<1 or not c or len(c)!=len(r) or len(c)!=len(s):
        raise ValueError("bad profile lengths")
    if any(type(x) is not int for x in c+r+s):
        raise ValueError("integer microseconds required")
    if any(x<=0 for x in c) or any(not 0<=x<=y for x,y in zip(r,c)) or any(x<0 for x in s):
        raise ValueError("invalid timing")
    if profile["sync_topology"] not in ("graph-end","per-layer"):
        raise ValueError("unknown topology")
    return c,r,s,t

def simulate(profile):
    c,r,s,t=validate(profile)
    previous=[0]*len(c); main=bg=0; output=[]; trace=[]
    for token in range(t):
        current=[]
        for layer,(compute,release,service) in enumerate(zip(c,r,s)):
            start=main
            if profile["sync_topology"]=="per-layer":
                start=max(start,previous[layer])
            main=start+compute
            ready=start+release
            begin=max(ready,bg)
            bg=begin+service
            current.append(bg)
            trace.append(dict(token=token,layer=layer,start=start,release=ready,
                              background_start=begin,background_finish=bg,main_finish=main))
        if profile["sync_topology"]=="graph-end":
            main=max(main,bg)
        output.append(main); previous=current
    return dict(outputs_us=output,drain_us=max(main,bg),trace=trace)

def dag_oracle(profile):
    """Independent weighted longest path over explicit dependency graph."""
    c,r,s,t=validate(profile)
    pred={"root":[]}; main="root"; bg="root"; outputs=[]
    for token in range(t):
        for layer,(compute,release,service) in enumerate(zip(c,r,s)):
            a=f"{token}:{layer}:start"; m=f"{token}:{layer}:end"
            q=f"{token}:{layer}:release"; f=f"{token}:{layer}:background"
            pred[a]=[(main,0)]
            if token and profile["sync_topology"]=="per-layer":
                pred[a].append((f"{token-1}:{layer}:background",0))
            pred[m]=[(a,compute)]
            pred[q]=[(a,release)]
            pred[f]=[(q,service),(bg,service)]
            main=m; bg=f
        out=f"{token}:output"
        pred[out]=[(main,0)]
        if profile["sync_topology"]=="graph-end":
            pred[out].append((bg,0))
        main=out; outputs.append(out)
    values={}
    todo=set(pred)
    while todo:
        ready=[v for v in todo if all(p in values for p,_ in pred[v])]
        if not ready:
            raise ValueError("cycle")
        for v in ready:
            values[v]=max((values[p]+w for p,w in pred[v]),default=0)
            todo.remove(v)
    return [values[v] for v in outputs],max(values[main],values[bg])
