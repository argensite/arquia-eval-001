"""Recompute input commitments, raw output identities and decisions without a model."""
import json, pathlib, zipfile, sys
from controls import ORDER, turns, results
from evaluate import spec, digest, messages, evaluate
def verify(root,archive):
    if digest(archive.read_bytes())!=spec['seed_zip_sha256']:
        raise ValueError('unexpected seed archive')
    with zipfile.ZipFile(archive) as z:
        seed=z.read(spec['seed_text'])
    weights=set()
    for name, order, scorer in [('observed',spec['order'],evaluate), ('exploratory',ORDER,results)]:
        folder=root/name
        packet=json.loads((folder/'results.json').read_bytes())
        if packet['model']!=spec['model'] or packet['backend']!=spec['backend']:
            raise ValueError('model identity')
        got=scorer(packet)
        if got!=json.loads((folder/'scores.json').read_bytes()):
            raise ValueError('scoring discrepancy')
        for i,((arm,rev),batch) in enumerate(zip(order,packet['batches'])):
            weights.add(batch['weights'])
            raw=(folder/f'raw-{i}.txt').read_bytes()
            if digest(raw)!=batch['output_sha256'] or json.loads(raw)!={'actions':batch['actions']}:
                raise ValueError('output mismatch')
            if name=='exploratory':
                if not 0<=batch['pad_n']<=16000 or batch['tokens']['prompt_tokens']!=batch['target_tokens']:
                    raise ValueError('length mismatch')
                msg=turns(arm,rev,seed,batch['pad_n'])
            else:
                msg=messages(rev,seed if arm=='seed' else b'')
            if digest(json.dumps(msg,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())!=batch['messages_sha256']:
                raise ValueError('input mismatch')
        print(name, 'consistent',len(order),'batches')
    if len(weights)!=1:
        raise ValueError('weights changed')
if __name__=='__main__':
    verify(pathlib.Path(__file__).resolve().parent,pathlib.Path(sys.argv[1]))
