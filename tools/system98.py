from system97 import *
root=Path('outputs/benchmark98')
cfg=read(Path('configs/benchmark98.json'))
class System(Pipeline):
    def __init__(self,a):
        super().__init__(root/a,Scope.model_validate(cfg),Settings(harness_version='V9.8',openai_model=MODEL))
        self.settings=self.settings.model_copy(update=dict(openai_requests_per_minute=65))
if __name__=='__main__':
    g=System('main')
    g.screen()
    g.order()
    g.investigate_all()
