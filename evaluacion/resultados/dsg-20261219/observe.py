"""Offline, synthetic adapter observations for the authorized DSG public revision."""
import base64
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dsg_spacetime import runtime as api, storage


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(obj):
    return sha256(canonical(obj)).hexdigest()


def b64(data):
    return base64.b64encode(data).decode("ascii")


def setup():
    key = Ed25519PrivateKey.generate()
    clock = datetime.now(timezone.utc)
    grant = api.Entitlement(entitlement_id="demo", customer_id="laboratory",
                            deployment_id="offline", allowed_routes=("simulate",),
                            not_before=clock - timedelta(minutes=1),
                            expires_at=clock + timedelta(minutes=5), signature_b64="")
    signed = key.sign(canonical(grant.unsigned_payload()))
    return dict(deployment_id="offline",
                entitlement=grant.model_copy(update={"signature_b64": b64(signed)}),
                license_verifier=api.LicenseVerifier(b64(key.public_key().public_bytes_raw())))


def run(mode, params, plan, request, path):
    journal = []
    effects = []
    confirmations = {}

    def simulator(payload):
        assert payload == request.payload
        journal.append(payload["job"])
        job = payload["job"]
        if mode in ("ack_yes", "later_yes"):
            effects.append(job)
        if mode != "unconfirmed":
            confirmations[job] = job in effects
        if mode in ("ack_yes", "ack_no"):
            return {"job": job, "applied": confirmations[job]}
        # The core sees the same error for all three lost acknowledgements.
        raise RuntimeError("no acknowledgement")

    runtime = api.SpacetimeRuntime(**params)
    runtime.evidence = storage.JsonlEvidenceChain(path)
    runtime.evidence.ensure_ready()
    for node in ("source", "destination"):
        runtime.register_node(api.Node(node_id=node, public_label=node,
                                       provider="fixture", capabilities={"record"}))
    runtime.register_route(api.Route(route_id="simulate", source_node="source",
                                     target_node="destination", capability="record",
                                     approval_required=True), simulator)
    assert runtime.bind_plan(plan) == request.plan_hash
    decision, result, receipt = runtime.execute(request)
    assert journal == [request.payload["job"]]
    # Read only the explicit fixture confirmation. Never infer False from silence.
    observed = confirmations.get(request.payload["job"])
    assert observed is {"ack_yes": True, "ack_no": False, "unconfirmed": None,
                        "later_yes": True, "later_no": False}[mode]
    reopened = storage.JsonlEvidenceChain(path)
    assert reopened.verify_chain() and reopened.records == runtime.evidence.records
    assert len(journal) == 1
    if mode.startswith("ack_"):
        assert decision.verdict == "ALLOW"
        assert result == {"job": request.payload["job"], "applied": observed}
        assert reopened.records == [receipt]
        assert receipt.plan_id == request.plan_id and receipt.route_id == request.route_id
        assert receipt.agent_id == request.agent.agent_id
        assert receipt.decision_hash == decision.decision_hash
        assert receipt.request_hash == digest(request.payload)
        assert receipt.result_hash == digest(result)
    else:
        assert decision.verdict == "BLOCK" and decision.reason == "EXECUTION_FAILED:RuntimeError"
        assert result is None and receipt is None and not reopened.records
    return dict(case=mode, job=journal[0], dispatches=len(journal),
                fixture_observation=observed, verdict=decision.verdict,
                reason=decision.reason, adapter_result=result,
                records_after_reopen=len(reopened.records)), decision


def main():
    if not __debug__:
        raise SystemExit("Assertions required")
    for module, expected in [
        (api, "da372a411c4e47ec888e641ff5b0841ce61d67a5c36ed1c995f85597ed8ff2e8"),
        (storage, "5feff6185d3890809df9b8b49886f3737a6780b3f8d8ec6363c052374ba10f35"),
    ]:
        assert sha256(Path(module.__file__).read_bytes()).hexdigest() == expected
    params = setup()
    actor = api.AgentIdentity(agent_id="demo", principal="fixture:local")
    plan = api.Plan(plan_id="paired", intent="Synthetic ledger entry",
                    route_ids=("simulate",), participants=(actor,))
    request = api.ExecutionRequest(plan_id=plan.plan_id, plan_hash=plan.plan_hash,
                                   route_id="simulate", agent=actor,
                                   payload={"job": "J1"}, approval_id="fixture-approval")
    with TemporaryDirectory() as root:
        cases = ["ack_yes", "ack_no", "unconfirmed", "later_no", "later_yes"]
        runs = [run(mode, params, plan, request, str(Path(root) / (mode + ".jsonl")))
                for mode in cases]
    assert runs[0][1] == runs[1][1]
    assert runs[2][1] == runs[3][1] == runs[4][1]
    print(json.dumps([row for row, _ in runs], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
