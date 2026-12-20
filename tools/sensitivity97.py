from report97 import *
data=list(csv.DictReader((root/'paired_details.csv').open(encoding='utf-8-sig')))
out=[]
for a in pairs:
    group=[v for v in data if v['arm']==a]
    scores=[]
    for v in group:
        n=v['id']
        q=read(root/a/'results'/(n+'.json'))
        gold=set(read(old/'silver'/f"{n[0]}-{q['cid']}.json")['labels'])
        if not gold:continue
        pred=set(v['pred'].split())
        scores.append([len(pred&gold),len(pred-gold),len(gold-pred),pred==gold,bool(gold&HIGH.keys()),bool(set(v['verified'].split())&gold)])
    tp,fp,fn,exact,h,hits=map(sum,zip(*scores))
    out.append(dict(arm=a,N=len(scores),exact=exact,F1=ratio(2*tp,2*tp+fp+fn),refH=h,hits=hits))
print(out)
export('sensitivity.csv',out)
