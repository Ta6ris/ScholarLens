"""Materialize only immutable V8.6 inputs, never prior decisions."""
from pathlib import Path
from hashlib import sha256
from citationscope.v8 import read,save,digest
from citationscope.v7 import edge_for
from shutil import copyfile

def prepare(config,output):
    c=read(config)
    src=Path(c['frozen'])
    frozen=read(src/'freeze.json')
    def checked(name):
        p=src/name
        if sha256(p.read_bytes()).hexdigest()!=frozen[name]:
            raise ValueError(name)
        return read(p)
    sel=checked('selection.json')
    people=read(src/'identity.json')
    if read(src/'identity-freeze.json')!=dict(identity=digest(people),selection=digest(sel)):
        raise ValueError('identity snapshot')
    targets={k:sel['targets'][k] for k in c['inputs']}
    assert len(targets) in (1,2) and c['investigate']==20 and c['model']==sel['config']['model']
    output.mkdir(parents=True,exist_ok=False)
    subset={}
    for k,t in targets.items():
        d=checked(k+'-snapshot.json')
        rows=checked(k+'-ranked.json')[:20]
        assert t['selected']==[x['id'] for x in rows]
        for x in rows:
            eid=edge_for(d,x).evidence_id
            doc=x['doc']
            assert sha256((Path('data')/doc['file']).read_bytes()).hexdigest()==doc['sha256']==people[eid]['pdf']
            subset[eid]=people[eid]
        for suffix in ['-snapshot.json','-ranked.json','-global.json']:
            copyfile(src/(k+suffix),output/(k+suffix))
    assert len(subset)==20*len(targets)
    new=dict(config=c,targets=targets,works=sel['works'],parent=digest(sel))
    save(output/'selection.json',new)
    save(output/'identity.json',subset)
    save(output/'identity-freeze.json',dict(selection=digest(new),identity=digest(subset)))
    print('paired',len(subset))

if __name__=='__main__':
    prepare(Path('configs/v87.json'),Path('outputs/v87-main-01'))
