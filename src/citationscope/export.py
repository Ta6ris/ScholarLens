"""Offline projection of the locked investigation and blind votes into console records."""

from collections import Counter
from .citation_graph import read, save, digest, edge_for
from .store import Store

LABELS = dict(
    adoption="方法采用",
    extension="方法扩展",
    praise="明确正面评价",
    resource="资源复用",
    comparison="基线比较",
    background="背景引用",
    limitation="局限性讨论",
    protocol="配置复用",
)
HIGH = dict(adoption="METHOD_ADOPTION", extension="METHOD_EXTENSION", praise="POSITIVE_EVALUATION")


def report(root):
    spec = read(root / "scope.json")
    scope = spec["scope"]
    store = Store(root / "cache", "live")
    events = store.events("llm")
    start = (store.events("http") or events or [{}])[0].get("at")
    store.close()
    works, rows, cases, people, claims, traces, agent = [], [], [], [], [], [], []
    labels = Counter()
    summary = []
    for i, rep in enumerate(read(root / "representatives.json"), 1):
        d = read(root / f"graph-{i}.json")
        rank = read(root / f"rank-{i}.json")
        w = dict(
            title=rep["paper"]["title"],
            key=str(i),
            pool=len(d["pool"]),
            raw=len(d["raw"]),
            ranked=len(read(root / f"cards-{i}.json")["cards"]),
            picks=[],
            sources=d["notes"],
            attempted=len(rank["ids"]),
            candidates=len(rank["ids"]),
            body_located=0,
            status=Counter(),
        )
        works.append(w)
        for n, cid in enumerate(rank["ids"], 1):
            name = f"{i}-{n:02}"
            x = read(root / "previews" / f"{i}-{cid}.json")
            q = read(root / "results" / f"{name}.json")
            audit = read(root / "votes" / f"{name}.json")
            if q["preview"] != digest(x) or audit["hash"] != digest(q):
                raise ValueError("broken audit chain")
            edge = edge_for(d, x)
            eid = edge.evidence_id
            votes = audit["votes"]
            facts = q["facts"]
            accepted = [f for f in facts if all(votes[digest(f)[:12]][:3])]
            positive = [f for f in accepted if f["intent"] in HIGH and votes[digest(f)[:12]][3]]
            bound = bool(x.get("reference") and x.get("spans") and x.get("doc"))
            if not bound:
                positive = []
                accepted = []
            grade = ("A" if q["credentials"] else "B") if positive else ""
            stop = q["trace"][-1]["action"] if q["trace"] else "unavailable"
            if q["trace"]:
                stop = q["trace"][-1].get("stop", stop)
            status = "VERIFIED" if accepted else "NEEDS_REVIEW" if x["doc"] else "UNVERIFIABLE"
            tags = list(dict.fromkeys(LABELS[f["intent"]] for f in accepted))
            labels.update(tags)
            w["body_located"] += int(bound)
            w["status"][status] += 1
            w["picks"].append(dict(id=eid, title=q["citing"], why=rank["reasons"][n - 1], grade=grade))
            people.extend(q["credentials"])
            steps = [
                dict(
                    action=s["action"],
                    question=s["gap"] or s.get("coverage", ""),
                    result=s.get("receipt") or s["errors"],
                )
                for s in q["trace"]
            ]
            traces.append(
                dict(evidence_id=eid, steps=steps, stop=stop, reason=steps[-1]["question"] if steps else "")
            )
            for s in steps:
                agent.append(
                    dict(
                        action=s["action"],
                        tool="reader",
                        at=name,
                        evidence_ids=[eid],
                        observation=s["question"],
                        result=str(s["result"]),
                        decision=s["action"],
                    )
                )
            for f in accepted:
                e = f["evidence"][0]
                claims.append(
                    dict(
                        evidence_id=eid,
                        action=f["statement"],
                        kind=LABELS[f["intent"]],
                        page=e["page"],
                        proof=e["quote"],
                        role="PDF p." + str(e["page"]),
                        evidence_fragments=[dict(page=z["page"], text=z["quote"]) for z in f["evidence"][1:]],
                    )
                )
                if f in positive:
                    cases.append(
                        dict(
                            evidence_id=eid,
                            case_id=eid + "-" + digest(f)[:10],
                            page=e["page"],
                            evidence_span=e["quote"],
                            evidence_type="SUBSTANTIVE_POSITIVE_IMPACT",
                            impact_types=[HIGH[f["intent"]]],
                            target_contribution=f.get("object"),
                            citing_action=f["statement"],
                            limitations=["自动复核，未人工标注"],
                            grade=grade,
                            source_url=x["doc"]["url"],
                            pdf_sha256=x["doc"]["sha256"],
                        )
                    )
            rows.append(
                dict(
                    evidence_id=eid,
                    code=name,
                    target=d["target"],
                    citing=x["paper"],
                    document=x["doc"],
                    reference=x.get("reference"),
                    status=status,
                    author_overlap=x["overlap"],
                    labels=tags,
                    stop=stop,
                    findings=[],
                    excerpts=[
                        dict(s, quote=s["text"], context=s["next_sentence"], anchor=s["marker"])
                        for s in x["spans"]
                    ],
                    reason=" ".join(f["statement"] for f in accepted) or "未取得通过复核的事实。",
                )
            )
            summary.append(
                dict(
                    id=name,
                    title=q["citing"],
                    grade=grade,
                    credentials=[p["name"] for p in q["credentials"]],
                    independence=q.get("independence", {}).get("status"),
                    predicted_high=any(f["intent"] in HIGH for f in facts),
                    submitted=len(facts),
                    supported=sum(v[0] for v in votes.values()),
                    accepted=len(accepted),
                    intents=tags,
                    rounds=len(steps),
                    errors=sum(len(s["errors"]) for s in q["trace"]),
                    stop=stop,
                )
            )
    if len({r["evidence_id"] for r in rows}) != scope["representatives"] * scope["candidates_per_work"]:
        raise ValueError("incomplete or repeated relations")
    pdf = {r["document"]["sha256"] for r in rows if r["document"]}
    located = sum(w["body_located"] for w in works)
    status = Counter(r["status"] for r in rows)
    count = sum(bool(r["document"]) for r in rows)
    b = sum(bool(s["grade"]) for s in summary)
    coverage = dict(
        per_work=works,
        candidates=len(rows),
        attempted=len(rows),
        body_located=located,
        pdf_obtained=count,
        distinct_pdf_hashes=len(pdf),
        verified_labels=labels,
        status=status,
        decisions=len(agent),
        model_request_outcomes=Counter(e["result"] for e in events),
        location_rate_of_pdfs=located / max(count, 1),
        classification_rate_of_located=status["VERIFIED"] / max(located, 1),
        high_value=dict(
            distinct_papers=len({r["document"]["sha256"] for r, s in zip(rows, summary) if s["grade"]}),
            b_papers=b,
            a_papers=sum(s["grade"] == "A" for s in summary),
        ),
    )
    for key, value in dict(
        manifest=dict(scope=scope, started_at=start, version=spec["version"]),
        summary=summary,
        evidence=rows,
        high_value_evidence=cases,
        important_people=people,
        important_teams=[],
        ecosystem=[],
        impact_claims=claims,
        research_traces=traces,
        agent=agent,
        coverage=coverage,
    ).items():
        save(root / (key + ".json"), value)
    if spec["version"] == "9.8":
        from .scholar_report import generate

        generate(root)
    return summary
