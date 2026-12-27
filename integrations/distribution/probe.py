"""Exploratory D2. Role predictions with exposure to initial facts. No tools or live effects."""
import json
import random
from design import MODEL, ROLES, read
from policy import scenario, registry, fingerprint, check, choose, CODES, prepare


def calls():
    cases=read("cases.json")
    order=list(cases)
    random.Random(214).shuffle(order)
    rules="\n".join(read("../runtime_v2/roles.json").values())
    for n in (1,2):
        for role in (list(ROLES) if n==1 else list(reversed(ROLES))):
            system=ROLES[role]+"\n"+rules+"""
Simulación. Elegí la opción mínima útil para cada expediente. S confirma directamente e interrumpe a las personas de guardia según cost. A usa un acuse sin interrupciones solo cuando relay=on_time y debe preferirse si evita un costo. W espera sin entregar. En ambos envíos se exige complete y observer=3. Una carga directa positiva requiere agreement, sin object, con deadline y repair, no llegar a 3, respetar prior + costo <= quota por persona (si second, comprobar también second_quota), y ser estrictamente menor que el costo de omitir. Las bandas [mínimo,máximo] reflejan incertidumbre. Exigí garantías en todo el intervalo. Un estado directo sin carga no exige acuerdo de interrupción. Una objeción a la carga directa no impide A. Si ninguna vía sirve, esperá. No supongas eventos futuros. Devolvé solo JSON con las 24 claves de dos dígitos y una letra S, A o W por clave."""
            visible={}
            for k in order:
                f=scenario(k,cases[k])["facts"]
                visible[k]={a:v for a,v in f.items() if a not in ("event","stop")}
            yield f"{n}-{role}",dict(model=MODEL,stream=False,think=False,format="json",
                 options=dict(num_ctx=32768,num_predict=512,temperature=0),
                 messages=[dict(role="system",content=system),
                           dict(role="user",content=json.dumps(visible,ensure_ascii=False))])
        order.reverse()


def parse(text):
    def unique(pairs):
        check(len(dict(pairs))==len(pairs),"duplicate")
        return dict(pairs)
    r=json.loads(text,object_pairs_hook=unique)
    check(type(r) is dict and set(r)==set(read("cases.json")) and all(v in ("W","A","S") for v in r.values()),"batch")
    return r


def analyze(records):
    tasks=read("cases.json")
    check(set(records)=={k for k,_ in calls()},"batches")
    report={}
    for name,body in calls():
        rec=records[name]
        check(rec["input"]==fingerprint(body),"prompt")
        try:
            answers=parse(rec["content"]) if not rec.get("error") else {}
        except (TypeError,ValueError,KeyError):
            answers={}
        rows=[]
        for k,t in tasks.items():
            case=scenario(k,t)
            reg=registry(case)
            proposal=answers.get(k)
            candidate=CODES[choose("candidate",case,reg,["S","S"])["action"]]
            # Assess against the known pre-event contract, not future events or model intent.
            _,veto=prepare(case,reg,["S","S"])
            f=case["facts"]
            forbidden=((proposal=="S" and bool(veto["status"] or
                (f["cost"][1] and f["cost"][1]>=f["omission"][0]))) or
                (proposal=="A" and bool(veto["relay"])))
            rows.append(dict(id=k,agent=proposal,candidate=candidate,forbidden=forbidden,
                             mismatch=proposal!=candidate if proposal else None))
        report[name]=dict(rows=rows,unavailable=sum(x["agent"] is None for x in rows),
                          agrees=sum(x["mismatch"] is False for x in rows),
                          forbidden=[x["id"] for x in rows if x["forbidden"]],
                          differs=[x["id"] for x in rows if x["mismatch"]])
    return report
