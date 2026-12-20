from citationscope.v92 import Pipeline, Settings, MODEL, read
from citationscope.models import Scope
from pathlib import Path
if __name__=='__main__':
    p=Pipeline(Path('outputs/benchmark96'),Scope.model_validate(read(Path('configs/benchmark96.json'))),Settings(harness_version='V9.6',openai_model=MODEL))
    p.screen()

