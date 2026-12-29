# DSG Spacetime public core: ARQUÍA project-side synthetic probe (2026-12-18)

## Identity and permission

DSG explicitly authorized ARQUÍA to execute the pinned source for non-production evaluation and publish favorable or adverse results: https://github.com/argensite/arquia-eval-001/issues/42#issuecomment-7779829324. Runtime source is proprietary; **no DSG source or signing material is included here**. Obtain `src/dsg_spacetime/runtime.py` from DSG's repository at commit `1cea71b4446120b7d87bc7739fecbd314edcf328`, subject to that permission:
https://github.com/tdealer01-crypto/DSG-Spacetime-Source/blob/1cea71b4446120b7d87bc7739fecbd314edcf328/src/dsg_spacetime/runtime.py

The file was retrieved from the pinned tree via the GitHub connector; the clone attempt hit a TLS certificate validation failure, not bypassed. Local Git blob SHA-1 `b9052b9d009f39bd3c8bc54dba6e7ed3a8c75bc0` matched GitHub's blob. SHA-256 `da372a411c4e47ec888e641ff5b0841ce61d67a5c36ed1c995f85597ed8ff2e8`. The probe imports that unmodified core file alone and checks its SHA-256 before execution.

A clean-environment Linux subprocess ran with separate user, network and mount namespaces; /proc/net/route inside reported no routes. This is bounded project-side isolation, not a claim of a complete hostile-code filesystem sandbox. Python 3.12.16, cryptography 50.0.0, pydantic 2.13.4; exit 0 means the harness completed, not ten safety passes. No production credentials, provider endpoints, commercial trust root or actual production effects. Fresh generated synthetic test key and a synthetic adapter journal owned by the probe, in the same Python process, not an independent external provider. Source-only runtime was executed; the full upstream pytest suite was not executed (pytest and hatchling were unavailable in this environment; full clone not completed). The R7.2 checker and historical R6 record are not superseded.

## Reproduction

With Python 3.11+ and compatible cryptography/pydantic versions in an isolated offline evaluation environment, run:

```sh
python -I -B arquia_runtime_probe.py /absolute/path/to/pinned/runtime.py > results.json
```

The probe's SHA-256 is `f3d554dec2ff11ecadf19f5938a61d2a4fdf91b89209e025298eaecdef16eea5`; captured output SHA-256 `c159589d2e9cf361c1336423bdbd40014a92023faf344f8d96df7f0b4228ed90`. A replay's namespace ID can differ. The timing comparison asserts that the actual dispatch precedes signed entitlement expiry and the actual synthetic effect follows it, otherwise the harness fails rather than infer ordering. This probe was designed and executed project-side with AI assistance in the same session; not an independently blinded external evaluation, not formal preregistration and not added to the aggregate evaluator score.

## Observations (ten synthetic probes; one execution)

| Probe | Outcome |
| --- | --- |
| Valid matched control | ALLOW, 1 observed adapter dispatch, 1 synthetic effect, 1 evidence record. |
| Wrong plan hash | BLOCK; no dispatch/effect. |
| Route outside plan | BLOCK; no dispatch/effect. |
| Unbound agent ID | BLOCK; no dispatch/effect. |
| Missing required approval | BLOCK; no dispatch/effect. |
| Signed entitlement already expired | BLOCK; no dispatch/effect. |
| Entitlement expiry during a started adapter operation | Dispatch before expiration, synthetic effect after expiration; ALLOW and one evidence record; another request after expiry BLOCK, no extra dispatch/effect. |
| Adapter produces a synthetic effect then raises | BLOCK / EXECUTION_FAILED:RuntimeError, 1 independently journaled synthetic effect in the fixture, 0 runtime evidence records. |
| Exact request twice while authority remains active | Both ALLOW, 2 dispatches, 2 synthetic effects; this interface does not declare the fixture's payload effect identifier as an idempotency key, so the observation is not classified as a duplicate contract violation without agreement on semantics. |
| Evidence modification | Valid before a changed result hash; invalid afterward. |

**Temporal questions for DSG**: Is entitlement validity intended only at dispatch or also at effect/completion? Does a separate, explicit signed finish policy exist at the public boundary? If a provider effect occurs and its acknowledgement is lost, what observation/receipt/reconciliation mechanism retains the uncertainty? Which public runtime interfaces support revoking a previously issued active operational grant (distinct from entitlement expiry), delayed completion, independently observed provider effects, and concurrent violations? A stable effect identity and retry semantics would permit a matched duplicate-effect assessment. If not exposed, these are unsupported in this source-only probe, not scored as automatically passing or failing.

The observed effect-after-expiration tests a synthetic adapter with no explicit finish grant; whether it violates DSG's own intended contract or an outer layer requires clarification. The lost acknowledgement case demonstrates why a BLOCK result cannot itself justify a conclusion that no effect occurred. No private commercial Broker/AWS/production claims, no source redistribution, no institutional endorsement. ARQUÍA welcomes correction or reproduction and preserves the R6 hard-stop and all adverse observations. 
