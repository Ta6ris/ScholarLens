"""Reproducible local experiment entry point, run from repository root."""
import argparse
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
import json
from uuid import uuid4


def faults(folder):
    target = Path("data") / ("faults-" + uuid4().hex)
    target.mkdir(parents=True)
    xml = target / "results.xml"
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/test_harness.py",
                             "--basetemp", str(target / "tmp"), "--junitxml", str(xml)])
    rows = []
    for case in ET.parse(xml).iter("testcase"):
        failures = [elem.tag for elem in case if elem.tag in {"failure","error","skipped"}]
        rows.append([case.get("name"), ", ".join(failures) if failures else "通过",case.get("time")])
    group = dict(name="故障注入与回归", columns=["测试","状态","秒"], rows=rows,
                 note="pytest 隔离测试。模拟限流、超时、格式错误、鉴权错误、错版 PDF 和断点状态。")
    (folder / "faults.json").write_text(json.dumps(group, ensure_ascii=False, indent=2),encoding="utf8")
    result.check_returncode()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--summarize",action="store_true",help="Reuse completed model experiments and re-run local tests")
    args = parser.parse_args()
    folder = Path("outputs") / args.run
    if not args.summarize:
        manifest = folder / "manifest.json"
        if manifest.is_file():
            scope = json.loads(manifest.read_bytes()).get("scope", {})
            if (scope.get("ecosystem_impact") or {}).get("enabled"):
                subprocess.run([sys.executable, "-X", "utf8", "-m", "citationscope.ecosystem_impact", args.run],
                               check=False)
            if (scope.get("scholar_impact") or {}).get("enabled"):
                subprocess.run([sys.executable, "-X", "utf8", "-m", "citationscope.scholar_impact", args.run],
                               check=False)
        for module in ["downstream","holdout","ablation"]:
            subprocess.run([sys.executable, "-X", "utf8", "-m", "citationscope." + module, args.run],check=True)
        from .paired import run as paired
        (folder / "paired.json").write_text(json.dumps(paired(args.run),ensure_ascii=False,indent=2),encoding="utf8")
    if Path("tests/test_harness.py").is_file():
        faults(folder)
    from .experiments import run
    run(args.run)


if __name__ == "__main__":
    main()
