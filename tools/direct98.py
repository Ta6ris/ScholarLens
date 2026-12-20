from system97 import System,Pipeline,Settings,MODEL,Scope,Path,cfg
class Direct(System):
    def __init__(self):
        self.arm='direct'
        Pipeline.__init__(self,Path('outputs/benchmark98/direct'),Scope.model_validate(cfg),Settings(harness_version='V9.8',openai_model=MODEL))
        self.settings=self.settings.model_copy(update=dict(openai_requests_per_minute=55))

