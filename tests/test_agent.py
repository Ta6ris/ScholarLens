from citationscope.investigator import run
from citationscope.ranking import select

P = {
    "1": "Introductory material.",
    "2": "A related system.",
    "3": "Original method.",
    "4": "Experiments.",
    "5": "Prior art.",
    "6": "More results.",
    "7": "We extend Delta [1] with a routing layer.",
}
I = dict(target="Delta", anchors=[dict(page=7, text=P["7"])], reference={"number": 1})


def finish(i, p, d):
    return dict(next="finish", facts=[dict(intent="extension", statement="Uses routing", ids=["P7S1"])])


def test_hidden():
    assert run(I, P, finish)["facts"]
    assert not run(I, P, finish, "observation")["facts"]


def test_ungrounded_retains_errors():
    def ask(i, p, d):
        assert isinstance(d["visible"], list) and "ids" not in p
        return dict(
            next="finish",
            facts=[
                dict(intent="adoption", statement="Uses model", evidence=[dict(page=7, quote="Fabrication")])
            ],
        )

    assert len(run(I, P, ask, "grounding")["facts"]) == 1


def test_fixed():
    info = dict(I, anchors=[dict(page=7, text=P["7"])])
    q = run(info, dict(P, **{"7": P["7"] + " " + ("Long sentence. " * 95)}), finish, "planning")
    assert q["trace"][0]["action"] == "page"


def test_partial():
    class Model:
        def ask(self, key, data, experiment_prompt):
            if data["attempt"] == 0:
                return {"rows": {"a": [1, 0, 2, "baseline"]}}
            assert len(data["cards"]) == 1
            return {"rows": {"b": [4, 0, 3, "extension"]}}

    assert select(dict(cards=[dict(id="a"), dict(id="b")], count=1), Model())["ids"] == ["b"]
