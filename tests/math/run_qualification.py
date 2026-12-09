#!/usr/bin/env python3
"""CPU-only qualification; emits receipts on a completed run, including failures."""
import argparse,hashlib,json,platform,subprocess,sys,traceback
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--report",type=Path,required=True)
    ap.add_argument("--profile",type=Path,default=HERE/"profiles/synthetic_baseline.json")
    args=ap.parse_args()
    report=dict(schema="llm-research-qualification/1",classification="CPU reference qualification",
                git_sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                python=platform.python_version(),machine=platform.machine(),
                theorem_results={},skipped={"LLM-M03":"native admission traces not collected",
                  "LLM-M05":"physical marginal values not calibrated (scalar footprint witnesses only)",
                  "LLM-M06":"separate transport contract suite",
                  "GPU":"not executed; no CUDA/DMA qualification"},status="FAIL")
    files=sorted(set(HERE.glob("*.py"))|{HERE/"witness_r01.json",args.profile.resolve(),
                 ROOT/"engine/src/poly/basinkv.hpp",ROOT/"docs/math/heterogeneous_kv_spec.md"})
    report["inputs_sha256"]={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name:sha(p) for p in files}
    report["input_manifest_sha256"]=hashlib.sha256(json.dumps(report["inputs_sha256"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    report["bounds"]={"geometry_small_page_bytes":[1,16],"size_bytes":"1..4P",
      "head_dimensions":[64,128,192,256,320,512],"quant_bits":[4,8],"run_lengths":[1,4,16,64],
      "exhaustive_sets":65536,"exhaustive_blocks":16,"random_sets":512,"random_seed":20261209,
      "schedule_layers":[1,2,4,8],"schedule_compute_us":[500,1500],"release_percent":[0,50,80,100],
      "background_us":[0,200,800,1800],"sweep_tokens":3}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    def write():
        args.report.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    write()
    def run(name,fn):
        row=dict(passed=0,failed=0,status="FAIL")
        report["theorem_results"][name]=row
        def check(ok,label):
            if not ok:
                row["failed"]+=1
                raise AssertionError(label)
            row["passed"]+=1
        try:
            fn(check)
            row["status"]="PASS"
        except Exception as exc:
            if row["failed"]==0:
                row["failed"]=1
            row["error"]=f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        print(name,row,flush=True)
        write()
    try:
        import re
        import test_m01_m02_geometry as geo
        import test_m04_m07_scheduling as sched
        import cas_witness
        profile=json.loads(args.profile.read_text())
        witness=json.loads((HERE/"witness_r01.json").read_text())
        def source(check):
            src=(ROOT/"engine/src/poly/basinkv.hpp").read_text()
            for key,value in {"block_size":16,"transfer_cap":8,"sink_blocks":4,
                              "sparse_blocks":112,"local_blocks":12}.items():
                check(bool(re.search(r"\b"+key+r"\s*=\s*"+str(value)+r"\s*;",src)),key)
        run("source-defaults",source)
        run("LLM-M01",geo.m01)
        run("LLM-M02",geo.m02)
        run("LLM-M04",lambda c:sched.m04(c,profile))
        run("LLM-M07-synthetic",lambda c:sched.m07(c,profile))
        run("CAS-R01",lambda c:cas_witness.qualify(c,witness))
        report["status"]="PASS" if all(x["status"]=="PASS" for x in report["theorem_results"].values()) else "FAIL"
    except Exception as exc:
        report["error"]=str(exc)
        traceback.print_exc()
    finally:
        write()
    return 0 if report["status"]=="PASS" else 1
if __name__=="__main__":
    sys.exit(main())
