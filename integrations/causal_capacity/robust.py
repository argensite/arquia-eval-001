"""D9. All arms generate the same three forecasts and all recommendations."""
import planner as p
from planner import b


def decide(tick,queue,history,t,registry,loss,visits,effort,served):
    options=p.eligible(tick,queue,history,t,registry)
    choices={name:min(options,key=lambda a:b.rank(name,a,t,queue,loss[:6],served,visits))
             for name in ('edf','rotation')}
    forecasts=(tick,dict(tick,slots=1),dict(tick,available=sorted(tick['available'])[1:]))
    rows=[]
    for plan in options:
        # First action already validated against current permissions and capacity.
        worlds=[p.forecast(plan,world,queue,history,t,registry,loss,visits,effort)
                for world in forecasts]
        scarce=tuple(sorted((len(set(queue[k]['eligible']) & set(tick['available'])),
                             queue[k]['deadline']-t,-queue[k]['units']) for k,_ in plan))
        rows.append(dict(now=plan,worlds=worlds,scarce=scarce,work=sum(a['work'] for a in worlds)))
    def rank(row,profile_first=False):
        worlds=row['worlds']
        def total(k):
            return sum(x[k] for x in worlds)
        cost=sum(sum(x['loss'][:6]) for x in worlds)
        profile=tuple(sorted((v for x in worlds for v in x['loss'][:6]),reverse=True))
        priorities=(profile,cost,-total('served')) if profile_first else (cost,-total('served'),profile)
        return (total('promised'),total('critical'),priorities,
                sum(sum(x['loss'][6:]) for x in worlds),max(max(x['staff']) for x in worlds),
                max(max(x['effort']) for x in worlds),total('wait'),-len(row['now']),row['now'])
    baseline=min(rows,key=rank)
    for row in rows:
        row['objections']=[(i,j) for i,(a,c) in enumerate(zip(row['worlds'],baseline['worlds']))
                            for j,(av,cv) in enumerate(zip(p.guards(a),p.guards(c))) if av>cv]
    chosen=min((x for x in rows if not x['objections']),
               key=lambda x:(x['scarce'],max(max(w['effort']) for w in x['worlds']),rank(x,True)))
    choices.update(candidate=chosen['now'],reinforced=baseline['now'],
                   distribution=min(rows,key=lambda x:rank(x,True))['now'])
    return choices,rows


if __name__=='__main__':
    import sys
    from trial import run
    run('D9',(610000,710000),sys.modules[__name__])
