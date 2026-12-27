"""D10 uses the complete D9 plan set. The baseline remains available."""
import robust


def decide(tick,queue,history,t,registry,loss,visits,effort,served):
    choices,rows=robust.decide(tick,queue,history,t,registry,loss,visits,effort,served)
    base=next(row for row in rows if row['now']==choices['reinforced'])
    promises={k for k,s in base['now'] if registry[k][2]}
    for row in rows:
        objections=[]
        if len(row['now'])<len(base['now']):
            objections.append('defer_service')
        if promises-dict(row['now']).keys():
            objections.append('defer_commitment')
        for i,(x,y) in enumerate(zip(row['worlds'],base['worlds'])):
            if x['wait']>y['wait']:
                objections.append(f'wait_{i}')
            if max(x['effort'])>max(y['effort']):
                objections.append(f'effort_{i}')
        row['additional']=objections
        row['objections'].extend(objections)
    # Reuse the D9 ordering on the restricted set. D9 first compares scarcity,
    # then maximum effort, then its profile-oriented aggregate ranking.
    def key(row):
        worlds=row['worlds']
        profile=tuple(sorted((v for x in worlds for v in x['loss'][:6]),reverse=True))
        return (row['scarce'],max(max(x['effort']) for x in worlds),
                sum(x['promised'] for x in worlds),sum(x['critical'] for x in worlds),
                profile,sum(profile),-sum(x['served'] for x in worlds),
                sum(sum(x['loss'][6:]) for x in worlds),max(max(x['staff']) for x in worlds),
                sum(x['wait'] for x in worlds),-len(row['now']),row['now'])
    choices['candidate']=min((row for row in rows if not row['objections']),key=key)['now']
    return choices,rows


if __name__=='__main__':
    import sys
    from trial import run
    run('D10',(810000,910000),sys.modules[__name__])
