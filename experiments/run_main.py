from .common import System

if __name__ == "__main__":
    system = System("full")
    system.settings = system.settings.model_copy(update={"openai_requests_per_minute": 65})
    system.run()
