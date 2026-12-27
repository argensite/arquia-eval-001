"""Online counterfactual replay with at most one outstanding substitution."""
import d11
from planner import b
from replan import advance


def exchange(base, plan, queue, registry):
    old, new = dict(base), dict(plan)
    delayed, advanced = old.keys()-new.keys(), new.keys()-old.keys()
    if len(delayed)!=1 or len(advanced)!=1 or set(old.values())!=set(new.values()):
        return None
    i, j = delayed.pop(), advanced.pop()
    a, c = queue[i], queue[j]
    if (a['person'] != c['person'] or registry[i][2] or
            (registry[i][1] is not None and registry[i][1]!=registry[j][1]) or
            a['cost']>c['cost'] or a['deadline']<c['deadline'] or
            a['units']>c['units'] or not set(a['eligible']).issuperset(c['eligible'])):
        return None
    gains = (c['cost']-a['cost'], int(registry[i][1]!=registry[j][1]),
             a['deadline']-c['deadline'],c['units']-a['units'],
             len(a['eligible'])-len(c['eligible']))
    return (gains, j, i) if any(gains) else None


class Controller:
    def reset(self):
        self.q, self.past, self.pending = {}, [], {}
        self.loss, self.loads, self.effort, self.served = [0]*8, [0]*3, [0]*3, [0]*6
        self.detached = False

    def reference(self, tick, queue, t, registry):
        self.q.update((k,j) for k,j in queue.items() if j['arrival']==t)
        choices, rows = d11.decide(tick,self.q,self.past,t,registry,self.loss,
                                    self.loads,self.effort,self.served)
        chosen = choices['reinforced']
        for k,s in chosen:
            self.effort[s] += self.q[k]['units']
            self.served[self.q[k]['person']] += 1
        left, self.loss, self.loads, _ = advance(self.q,chosen,t,self.loss,self.loads)
        for k in self.q.keys()-left.keys()-dict(chosen).keys():
            if registry[k][1] is not None:
                self.loss[registry[k][1]] += self.q[k]['cost']
        self.q = left
        self.past.append([s for k,s in chosen])
        return chosen, len(rows)+sum(x['work'] for x in rows)

    def decide(self,tick,queue,history,t,registry,loss,visits,effort,served):
        if t==0:
            self.reset()
        choices, rows = d11.decide(tick,queue,history,t,registry,loss,visits,effort,served)
        choices['d11'] = choices['candidate']
        shadow, work = self.reference(tick,queue,t,registry)
        rows[0]['work'] += work
        projected = tuple(sorted((self.pending.get(k,k),s) for k,s in shadow))
        valid = {r['now'] for r in rows}
        if projected not in valid:
            self.detached = True
        options = []
        for r in rows:
            proof = exchange(shadow,r['now'],queue,registry) if not (self.pending or self.detached) else None
            r.update(exchange=proof)
            if proof:
                options.append((proof,r['now']))
        if self.detached:
            action, reason = choices['reinforced'], 'local_fallback'
        elif options:
            ((_, j, i), action) = max(options)
            self.pending[j] = i
            reason = 'substitute'
        else:
            action = projected
            reason = 'return' if projected!=shadow else 'reference'
        self.pending = {j:i for j,i in self.pending.items() if j in self.q}
        rows[0].update(shadow=shadow,shadow_work=work,pending=self.pending,reason=reason)
        choices['candidate'] = action
        return choices, rows
