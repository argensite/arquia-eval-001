"""Generate a network-free explorer from actual decisions in the 1,600-case grid."""
from itertools import product
from pathlib import Path
import json
from policy import scenario, registry, choose, CODES, ARMS


def render():
    bands=[[a,b] for a in range(4) for b in range(a,4)]
    results={}
    for i,j,consent,quota,relay in product(range(10),range(10),range(2),range(4),range(2)):
        case=scenario("grid",dict(task="unit",cost=bands[i],omission=bands[j],agreement=bool(consent),
                                  quota=quota,relay="on_time" if relay else "none"))
        reg=registry(case)
        results[f"{i}{j}{consent}{quota}{relay}"]="".join(
            CODES[choose(a,case,reg,["S","S"])["action"]] for a in ARMS)
    html=Path(__file__).with_name("template.html").read_text(encoding="utf8")
    return html.replace("__RESULTS__",json.dumps(results,separators=(",",":"))).replace("__BANDS__",json.dumps(bands))


if __name__=="__main__":
    with Path("simulador.html").open("x",encoding="utf8") as stream:
        stream.write(render())
