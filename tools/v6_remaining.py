"""Run only the six remaining frozen pairs. Two independent workers, one global SQLite gate."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from citationscope.v6_pair import ROOT, costs, freeze, read, run_one


def main():
    if not (ROOT/"smoke.json").exists() or read(ROOT/"smoke.json")["checked"] != 4:
        raise RuntimeError("Run smoke first")
    frozen = freeze(ROOT)
    halt = Event()

    def pair(sample):
        for branch in sample["order"]:
            if halt.is_set():
                return
            try:
                raw = run_one(ROOT,sample,branch)
                if raw["input"] != sample["input"]:
                    raise RuntimeError("Different input")
                if not raw["parsed"]:
                    arm=branch+"/"+sample["id"]
                    history=[x for x in costs(ROOT) if x["arm"]==arm]
                    if history and history[-1]["status"]!="200":
                        raise RuntimeError("Service unavailable")
            except Exception:
                halt.set()
                raise

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(pair, frozen["samples"][2:8]))


if __name__ == "__main__":
    main()
