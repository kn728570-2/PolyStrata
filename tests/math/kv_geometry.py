"""Exact CPU reference for cold KV page plans. Offsets are bytes."""
from fractions import Fraction
from math import gcd

def pages(offset, size, page=4096):
    if page <= 0 or offset < 0 or size < 0:
        raise ValueError("invalid byte interval")
    return set(range(offset//page, (offset+size-1)//page+1)) if size else set()

def expected_pages(size, page=4096, run=1):
    if min(size, page, run) <= 0:
        raise ValueError("positive size, page, run required")
    return 1 + Fraction(run*size-gcd(size,page), page)

def align(n,p):
    return ((n+p-1)//p)*p

def geometry(block, dim, bits):
    if block <= 0 or dim <= 0 or bits not in (4,8) or dim*bits%8:
        raise ValueError("unsupported geometry")
    return block*dim*bits//8, 8*block

def record_segments(layout, i, n, half, meta, page=4096):
    """Two payload segments, then optional metadata; one layer/head namespace.
    Split layouts keep scales in host RAM. Interleaved is packed, not padded.
    """
    if not 0 <= i < n or min(half,meta,page) <= 0:
        raise ValueError("bad record")
    if layout == "split-separate":
        return [(i*half,half),(align(n*half,page)+i*half,half)]
    if layout == "split-interleaved":
        start=i*2*half
    elif layout == "combined-packed":
        start=i*(2*half+meta)
    elif layout == "combined-aligned":
        start=i*align(2*half+meta,page)
    elif layout == "split-aligned":
        start=i*align(2*half,page)
    else:
        raise ValueError("unknown layout")
    segments=[(start,half),(start+half,half)]
    if layout.startswith("combined"):
        segments.append((start+2*half,meta))
    return segments

def plan(layout, selected, n, half, meta, page=4096, cached=()):
    result=set()
    for i in set(selected):
        for offset,size in record_segments(layout,i,n,half,meta,page):
            result.update(pages(offset,size,page))
    return result-set(cached)

def expected_separate(n,k):
    if n<2 or n%2 or not 0<=k<=n:
        raise ValueError("even aligned domain and valid selection required")
    return 2*k-Fraction(k*(k-1),n-1)
