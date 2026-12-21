from citationscope import investigator


def test_memory_ablation(monkeypatch):
    spans = {"a": {"page": "1", "quote": "original"}, "b": {"page": "2", "quote": "next"}}
    monkeypatch.setattr(investigator, "material", lambda *_: (spans, ["a"], []))

    def call(i, prompt, data):
        assert "history" not in data
        if i:
            assert "partially_read" not in data
        if i == 0:
            assert set(data["visible"]) == {"a"}
            return dict(next="page", query="2")
        if i == 1:
            assert set(data["visible"]) == {"b"}
            return dict(next="search", query="missing")
        if i == 2:
            assert not data["visible"]
            return dict(next="page", query="1")
        assert set(data["visible"]) == {"a"}
        if i == 3:
            return dict(
                next="finish",
                facts=[
                    dict(intent="praise", statement="saved", ids=["a"]),
                    dict(intent="praise", statement="lost", ids=["b"]),
                ],
            )
        assert data["repair"] == {"errors": ["cite exact visible IDs only"]}
        assert "saved" not in str(data) and "lost" not in str(data)
        return dict(next="finish", facts=[])

    result = investigator.run(dict(anchors=[]), {}, call, "memory")
    assert result["facts"] == []
    assert len(result["trace"]) == 5
