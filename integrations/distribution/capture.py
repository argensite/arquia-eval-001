"""One independent call per role per order. Use a new output folder. No network client."""
import json
import time
from pathlib import Path
from experiment import calls, fingerprint, parse


def capture(folder, invoke):
    folder=Path(folder)
    folder.mkdir(exist_ok=False)
    for name,body in calls():
        record=dict(input=fingerprint(body))
        start=time.monotonic()
        try:
            reply=invoke(body)
            record.update(content=reply["message"]["content"],usage=reply["usage"],model=reply["model"])
            parse(record["content"])
        except Exception as error:
            record["error"]=type(error).__name__
        record["seconds"]=round(time.monotonic()-start,4)
        with (folder/(name+".json")).open("x",encoding="utf-8") as out:
            json.dump(record,out,ensure_ascii=False,indent=2)
        print(name,record.get("error","ok"),record["seconds"],flush=True)
