"""Replay only the investigation and blind audit from frozen upstream materials."""
import argparse
import shutil
from pathlib import Path
from citationscope.models import Scope, Settings
from citationscope.v7 import read, save
from citationscope.v92 import Pipeline, MODEL


def prepare(source, root, indices):
    spec = read(source/'scope.json')
    reps = read(source/'representatives.json')
    if spec['version'] != '9.3' or spec['model'] != MODEL or len(set(indices)) != len(indices):
        raise ValueError('Expected distinct works from the matching V9.3 experiment')
    if not all(1 <= i <= len(reps) for i in indices):
        raise ValueError('Invalid work index')
    selected = [reps[i-1] for i in indices]
    cfg = spec['scope']
    cfg.update(representatives=len(indices), fulltext_limit=len(indices)*cfg['candidates_per_work'])
    if cfg.get('representative_titles'):
        cfg['representative_titles'] = [cfg['representative_titles'][i-1] for i in indices]
    scope = Scope.model_validate(cfg)
    provenance = dict(source=source.name, indices=indices, stage='frozen upstream')
    marker = root/'paired.json'
    if root.exists() and (not marker.exists() or read(marker) != provenance):
        raise ValueError('Use a separate paired output directory')
    save(marker, provenance)
    save(root/'representatives.json', selected)
    for name in ['scholar.json','directory.json']:
        shutil.copyfile(source/name, root/name)
    for j,i in enumerate(indices,1):
        for kind in ('graph','rank','cards','leads'):
            shutil.copyfile(source/f'{kind}-{i}.json',root/f'{kind}-{j}.json')
        ids = read(root/f'rank-{j}.json')['ids']
        if len(ids) != scope.candidates_per_work:
            raise ValueError('Incomplete rank')
        for n,cid in enumerate(ids,1):
            x = read(source/'previews'/f'{i}-{cid}.json')
            save(root/'previews'/f'{j}-{cid}.json', x)
            if x['doc']:
                path = Path(x['doc']['file'])
                if path.is_absolute() or path.drive or path.root or '..' in path.parts:
                    raise ValueError('Unexpected PDF path')
                pdf = root/'cache'/path
                pdf.parent.mkdir(parents=True,exist_ok=True)
                if not pdf.exists():
                    shutil.copyfile(source/'cache'/path,pdf)
                save(root/'identities'/f'{j}-{n:02}.json',read(source/'identities'/f'{i}-{n:02}.json'))
    return scope


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('root',type=Path)
    parser.add_argument('indices',type=int,nargs='+')
    parser.add_argument('--prepare-only',action='store_true')
    parser.add_argument('--prompt-key',action='store_true')
    parser.add_argument('--version',choices=['V9.4','V9.5'],default='V9.4')
    args = parser.parse_args()
    if (args.root/'scope.json').exists() and read(args.root/'scope.json')['version']!=args.version[1:]:
        parser.error('Use a new directory for another version')
    scope = prepare(args.source,args.root,args.indices)
    if not args.prepare_only:
        options = {}
        if args.prompt_key:
            from getpass import getpass
            options['openai_api_key'] = getpass('API key: ')
        settings = Settings(harness_version=args.version,openai_model=MODEL,**options)
        pipeline = Pipeline(args.root,scope,settings)
        pipeline.investigate((1,1,pipeline.rank(1)['ids'][0]))
        pipeline.run('analyze')
