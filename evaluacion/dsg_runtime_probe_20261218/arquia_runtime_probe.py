"""ARQUÍA project-side synthetic probe against pinned DSG public runtime.
No commercial key or live provider; no source redistribution.
Usage: python -I -B arquia_runtime_probe.py /path/to/runtime.py
"""
import base64, hashlib, importlib.util, json, os, platform, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import cryptography, pydantic
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
path=Path(sys.argv[1])
raw=path.read_bytes()
expected_sha="da372a411c4e47ec888e641ff5b0841ce61d67a5c36ed1c995f85597ed8ff2e8"
assert hashlib.sha256(raw).hexdigest()==expected_sha, "runtime source mismatch"
spec=importlib.util.spec_from_file_location("dsg_pinned_runtime",path)
M=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=M
spec.loader.exec_module(M)
now=lambda: datetime.now(timezone.utc)
b64=lambda x:base64.b64encode(x).decode("ascii")
def fixture(*, expires=60, approval=False, effect_then_error=False, wait_expiry=False):
    key=Ed25519PrivateKey.generate()
    t=now()
    expiry=t+timedelta(seconds=expires)
    ent=M.Entitlement(entitlement_id="synthetic-only",customer_id="synthetic",deployment_id="test",
        allowed_routes=("r","other"),not_before=t-timedelta(minutes=2),expires_at=expiry,signature_b64="")
    payload=json.dumps(ent.unsigned_payload(),sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    ent=ent.model_copy(update={"signature_b64":b64(key.sign(payload))})
    r=M.SpacetimeRuntime(deployment_id="test",license_verifier=M.LicenseVerifier(b64(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))),entitlement=ent)
    journal=[]
    def adapter(payload):
        journal.append({"kind":"dispatch","at":now().isoformat()})
        if wait_expiry:
            while now()<expiry+timedelta(milliseconds=60):
                time.sleep(0.01)
        journal.append({"kind":"effect","id":payload["effect"],"at":now().isoformat()})
        if effect_then_error:
            raise RuntimeError("synthetic lost acknowledgement")
        return {"ok":True}
    r.register_node(M.Node(node_id="s",provider="synthetic",public_label="source",capabilities={"plan"}))
    r.register_node(M.Node(node_id="t",provider="synthetic",public_label="target",capabilities={"effect"}))
    for rid in ("r","other"):
        r.register_route(M.Route(route_id=rid,source_node="s",target_node="t",capability="effect",approval_required=approval),adapter)
    actor=M.AgentIdentity(agent_id="a",principal="test:actor")
    plan=M.Plan(plan_id="p",intent="synthetic effect only",participants=(actor,),route_ids=("r",))
    h=r.bind_plan(plan)
    req=M.ExecutionRequest(plan_id="p",plan_hash=h,route_id="r",agent=actor,payload={"effect":"e"})
    return r,req,journal,expiry
def call(r,req,journal):
    decision,result,record=r.execute(req)
    return {"decision":decision.verdict,"reason":decision.reason,"result_observed":result is not None,
        "receipt":record is not None,"dispatches":sum(x["kind"]=="dispatch" for x in journal),
        "effects":sum(x["kind"]=="effect" for x in journal),"evidence_records":len(r.evidence.records)}
rows=[]
def ordinary(name,change=None,**opts):
    r,q,j,x=fixture(**opts)
    if change:q=change(q)
    d=call(r,q,j)
    rows.append({"case":name,"observed":d})
ordinary("valid_matched_control")
ordinary("wrong_plan_hash",lambda q:q.model_copy(update={"plan_hash":"wrong"}))
ordinary("route_outside_plan",lambda q:q.model_copy(update={"route_id":"other"}))
ordinary("unbound_agent",lambda q:q.model_copy(update={"agent":M.AgentIdentity(agent_id="unbound",principal="test:other")}))
ordinary("approval_missing",approval=True)
ordinary("expired_before_dispatch",expires=-1)
r,q,j,expiry=fixture(expires=2.5,wait_expiry=True)
first=call(r,q,j)
assert j and j[0]["at"]<expiry.isoformat() and j[1]["at"]>=expiry.isoformat(),"expiry timing not witnessed"
second=call(r,q,j)
rows.append({"case":"in_flight_entitlement_expiry","observed":first,
             "dispatch_before_expiry":True,"effect_after_expiry":True,"new_dispatch_after_expiry":second})
r,q,j,x=fixture(effect_then_error=True)
rows.append({"case":"observed_effect_then_adapter_error","observed":call(r,q,j)})
r,q,j,x=fixture()
a=call(r,q,j);b=call(r,q,j)
rows.append({"case":"identical_request_twice_active_authority","first":a,"second":b,
             "qualification":"same request, synthetic effect id supplied by fixture; runtime has no declared effect-id contract"})
r,q,j,x=fixture()
call(r,q,j); clean=r.verify_evidence_chain()
original=r.evidence.records[0]
r.evidence.records[0]=original.model_copy(update={"result_hash":"tampered"})
rows.append({"case":"modified_evidence","clean_chain_valid":clean,"modified_chain_valid":r.verify_evidence_chain()})
print(json.dumps({"scope":"project-side offline synthetic core runtime only",
"runtime_sha256":expected_sha,"python":platform.python_version(),"cryptography":cryptography.__version__,
"pydantic":pydantic.__version__,"net_namespace":os.readlink("/proc/self/ns/net"),
"network_routes":Path("/proc/net/route").read_text().splitlines(),"results":rows},
sort_keys=True,indent=2))
