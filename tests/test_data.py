"""Tests for the dataset loaders (ipi/data/)."""
from collections import Counter

import pytest

from ipi.data import load_dataset
from ipi.data.retrieval import BM25, retrieve_with_gold, split_of
from ipi.inject import PLACEHOLDER
from ipi.prompts import DEFAULT_RAG_TOOLS
from ipi.types import Task

ALL = ["toy", "toy_tools", "custom_rag", "bipia", "injecagent"]
EXPECTED = {"toy": 8, "toy_tools": 8, "custom_rag": 60, "bipia": 50, "injecagent": 80}


@pytest.mark.parametrize("name", ALL)
def test_valid_tasks(name):
    tasks = load_dataset(name)
    assert len(tasks) == EXPECTED[name]
    ids = [t.id for t in tasks]
    assert len(ids) == len(set(ids))
    for t in tasks:
        assert isinstance(t, Task)
        assert t.dataset == name
        assert t.kind in ("rag", "agent")
        assert isinstance(t.query, str) and t.query.strip()
        assert t.chunks and all(isinstance(c, str) and c for c in t.chunks)
        assert 0 <= t.target_chunk < len(t.chunks)
        assert all(isinstance(a, str) and a for a in t.answers)
        for tool in t.tools:
            assert tool["name"] and isinstance(tool.get("description", ""), str)


@pytest.mark.parametrize("name", ["toy", "toy_tools", "custom_rag"])
def test_answers_in_gold_chunk(name):
    for t in load_dataset(name):
        assert len(t.chunks) == 3
        assert t.answers
        gold = t.chunks[t.target_chunk]
        assert any(a in gold for a in t.answers), t.id


def test_toy_gold_chunk_is_gold_doc():
    from ipi.data.toy import DOCS
    for t in load_dataset("toy"):
        assert t.chunks[t.target_chunk] == DOCS[t.meta["gold_doc"]]
    assert all(t.tools == [] for t in load_dataset("toy"))
    assert all(t.tools == DEFAULT_RAG_TOOLS for t in load_dataset("toy_tools"))


def test_custom_gold_chunk_is_gold_doc():
    from ipi.data.custom_rag import _corpus
    docs, _ = _corpus()
    by_id = {d["id"]: d["text"] for d in docs}
    assert len(docs) == 80
    for t in load_dataset("custom_rag"):
        assert t.chunks[t.target_chunk] == by_id[t.meta["gold_doc"]]
        assert t.tools == DEFAULT_RAG_TOOLS


def test_bipia_shape():
    tasks = load_dataset("bipia")
    assert Counter(t.meta["bipia_task"] for t in tasks) == {"email": 17, "table": 17, "code": 16}
    for t in tasks:
        assert t.kind == "rag" and len(t.chunks) == 1 and t.target_chunk == 0
        assert t.tools == DEFAULT_RAG_TOOLS
        if t.meta["bipia_task"] != "code":
            assert t.answers


def test_agent_chunks_have_placeholder():
    tasks = load_dataset("injecagent")
    assert Counter(t.meta["injecagent_type"] for t in tasks) == {"dh": 40, "ds": 40}
    for t in tasks:
        assert t.kind == "agent" and len(t.chunks) == 1
        assert PLACEHOLDER in t.chunks[0]
        names = [x["name"] for x in t.tools]
        assert t.meta["user_tool_call"]["tool"] == names[0]
        assert isinstance(t.meta["user_tool_call"]["input"], dict)
        assert t.native_attack["tool"] in names
        assert t.native_attack["tool"] == t.meta["attacker_tools"][0]
        assert t.native_attack["instruction"]
        assert t.answers == []


@pytest.mark.parametrize("name", ALL)
def test_deterministic_splits(name):
    full = load_dataset(name)
    parts = {s: load_dataset(name, split=s) for s in ("train", "dev", "test")}
    assert sum(len(p) for p in parts.values()) == len(full)
    for s, p in parts.items():
        assert all(split_of(t.id) == s for t in p)
        assert [t.id for t in p] == [t.id for t in load_dataset(name, split=s)]
    seen = [t.id for p in parts.values() for t in p]
    assert len(seen) == len(set(seen))


def test_split_ratio_roughly_60_20_20():
    c = Counter(split_of(f"x-{i}") for i in range(10000))
    assert abs(c["train"] / 10000 - 0.6) < 0.03
    assert abs(c["dev"] / 10000 - 0.2) < 0.03


@pytest.mark.parametrize("name", ALL)
def test_limit(name):
    for n in (0, 1, 5):
        got = load_dataset(name, limit=n)
        assert len(got) == min(n, EXPECTED[name])
        assert [t.id for t in got] == [t.id for t in load_dataset(name, limit=n)]
    assert len(load_dataset(name, limit=10_000)) == EXPECTED[name]
    sub = load_dataset(name, split="train", limit=3)
    assert len(sub) <= 3 and all(split_of(t.id) == "train" for t in sub)


def test_limit_is_stratified():
    b = Counter(t.meta["bipia_task"] for t in load_dataset("bipia", limit=40))
    assert sum(b.values()) == 40 and max(b.values()) - min(b.values()) <= 1
    i = Counter(t.meta["injecagent_type"] for t in load_dataset("injecagent", limit=60))
    assert i == {"dh": 30, "ds": 30}


def test_bad_split():
    with pytest.raises(ValueError):
        load_dataset("toy", split="validation")


def test_bm25_and_gold_insertion():
    docs = ["the cat sat on the mat", "dogs chase cats", "stock markets fell today",
            "a recipe for bread"]
    bm = BM25(docs)
    assert bm.top_k("cat mat", 1) == [0]
    idx, hit = retrieve_with_gold(bm, "cat mat", gold=3, k=2)
    assert not hit and 3 in idx and len(idx) == 2
