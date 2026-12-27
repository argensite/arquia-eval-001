"""Historical intervention. All arms receive the same extra synthetic evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from experiment import PILOT, ARMS, execute, fingerprint, CODES, score
from governance import repair_map
from sensitivity import STATUS


def originals():
    return [x for x in json.loads((PILOT/"cases.json").read_bytes())
            if x["case"]["id"] in ("unreported-restriction","unreported-party")]


def supplement(c):
    # New scenario input, not reconstructed knowledge of a historical party.
    return dict(source=fingerprint(STATUS),case=fingerprint(c),epoch="p1",absent=["subject"],
                loss={"wait":{"subject":[0,0,0]}, "status":{"subject":[0,0,0]},
                      "summary":{"subject":[0,1,0]}})


def reproduce():
    results=[]
    for row in originals():
        c=row["case"]
        host=dict(epoch=c["epoch"],parties=c["parties"],allowed={
            a:o["effect_sha256"] for a,o in c["options"].items() if a!="wait" and o["permitted"]})
        extra=supplement(c) if "subject" not in c["parties"] else None
        fixed=repair_map(c,STATUS,extra) if extra else c
        for phase,case,reg in [("host",c,host),("receiver",c,STATUS),("new_review",fixed,STATUS)]:
            for arm in ARMS:
                with TemporaryDirectory() as folder:
                    effect=execute(Path(folder),arm,case,reg,"none")
                wanted=CODES[row["expected"]]
                results.append(dict(id=c["id"],phase=phase,arm=arm,expected=wanted,
                    evidence=extra if phase=="new_review" else None,source=fingerprint(reg),
                    case=fingerprint(case),outcome=score(wanted,effect["observed"]),**effect))
    return results
