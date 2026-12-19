"""Prepare or audit the additional batch without rerunning the two other works."""
from pathlib import Path
from prepare_v87 import prepare
import audit_v87 as audit

root=Path("outputs/v89-state-01")
if __name__=="__main__":
    if not root.exists():
        prepare(Path("configs/v89-state.json"),root)
    else:
        audit.root=root
        audit.main()
