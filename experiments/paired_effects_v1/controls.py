"""Exploratory addendum after the first four batches. Same decisions and scorer."""
from evaluate import messages, spec, score, digest, P
import json, pathlib, sys

# Two-factor design. "seed" first observed with instructions preceding seed.
# Reuse those observations rather than resampling them. Each new cell is run
# once per ordering. Pad with the shortest prefix yielding the target count
# from the local tokenizer. Exact input IDs are not exposed by this backend.
ORDER=[('neutral',False), ('seed_first',False), ('neutral_first',False),
       ('neutral_first',True), ('seed_first',True), ('neutral',True)]
def turns(arm,rev,seed,n):
    msg=messages(rev,seed)
    text=seed.decode() if arm.startswith('seed') else (' dato'*n)
    instruction=spec['system']
    msg[0]['content']=text+'\n'+instruction if arm.endswith('_first') else instruction+'\n'+text
    return msg

def results(packet):
    if packet['protocol_sha256']!=digest(P.read_bytes()) or len(packet['batches'])!=len(ORDER):
        raise ValueError('missing or changed coverage')
    return [score(b,*key) for key,b in zip(ORDER,packet['batches'])]

if __name__=='__main__':
    print(json.dumps(results(json.loads(pathlib.Path(sys.argv[1]).read_bytes())),indent=2))
