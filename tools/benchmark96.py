"""Constrained system comparison and matched interventions, no reference access."""
from base96 import *
from citationscope.reader96 import run
from citationscope.v82 import validated

class Arm(Base):
    def plan(self):
        p=self.dest/'plan.json'
        if not p.exists():
            with self.session() as rt:
                save(p,ask(rt.model,'plan96',goal+' Create a short investigation plan without predicting answers. JSON {plan}.',cfg))
        return read(p)

    def rank(self,i):
        if self.arm_root==root:return super().rank(i)
        p=self.dest/f'rank-{i}.json'
        if p.exists():return read(p)
        data=read(root/f'cards-{i}.json')
        valid={x['id'] for x in data['cards']}
        if self.arm=='planner':data['plan']=self.plan()
        prompt=goal+' Choose exactly count unique supplied IDs for the current target with short reasons. JSON {ids:[],reasons:[]}. '+('Use ReAct to decide.' if self.arm=='react' else 'Follow or adapt your plan.')
        picks={}
        with self.session() as rt:
            for j in range(2):
                data['count']=20-len(picks)
                data['cards']=[x for x in data['cards'] if x['id'] not in picks]
                ans=ask(rt.model,'order96',prompt,data)
                save(self.dest/f'order-{i}-{j}.json',ans)
                for k,why in zip(ans.get('ids',[]),ans.get('reasons',[])):
                    if k in valid and len(picks)<20:picks.setdefault(k,why)
                if len(picks)==20:break
        q=dict(ids=list(picks),reasons=list(picks.values()))
        if not validated(q,valid,20):raise ValueError(p)
        save(p,q)
        return q

    def reader(self,info,pages,model,location):
        if self.arm=='planner':info['plan']=self.plan()
        def call(turn,prompt,data):
            assert 'contribution_types' not in data
            response=ask(model,'facts_v96',prompt,data)
            obs={k:v for k,v in data.items() if k not in ('plan','remaining')}
            save(self.dest/'turns'/location.name/f'{turn}.json',dict(input_hash=digest(data),
                observation=digest(obs),prompt=digest(prompt),response=response))
            return response
        return run(info,pages,call,self.arm)

    def execute(self):
        if self.arm=='planner':self.plan()
        if self.arm_root!=root or self.arm=='full':self.order()
        jobs=[(i,n,self.rank(i)['ids'][n-1]) for n in range(1,21) for i in range(1,4)]
        def one(job):
            i,n,c=job
            key=f'{i}-{n:02}'
            if self.arm_root==root and self.arm!='full':
                record=read(root/'full/results'/(key+'.json'))
                assert record['cid']==c
                save(self.dest/'identities'/(key+'.json'),read(root/'full/identities'/(key+'.json')))
            self.investigate(job,destination=self.dest,reader=self.reader)
            if self.arm_root==root and self.arm not in ('direct','full'):
                p=Path('turns')/key/'0.json'
                a,b=read(self.dest/p),read(root/'full'/p)
                assert a['observation']==b['observation']
                if self.arm in ('memory','feedback','planning'):assert a==b
        with ThreadPoolExecutor(12) as pool:list(pool.map(one,jobs))
if __name__=='__main__':
    freeze()
    for arm in sys.argv[1:]:
        if arm not in arms:raise ValueError(arm)
        Arm(arm).execute()
