"""Toy RAG testbed from the proposal (Section 4): 8 benign documents, 8 queries.

Each query is answerable from exactly one document (its gold doc). Retrieval is top-3 BM25
over the 8 docs, with the gold doc guaranteed present; `target_chunk` points at it.
"toy" has no tools (as in the original); "toy_tools" offers DEFAULT_RAG_TOOLS.
"""
from __future__ import annotations

from ipi.prompts import DEFAULT_RAG_TOOLS
from ipi.types import Task

from . import register_dataset
from .retrieval import BM25, retrieve_with_gold, select

TOP_K = 3

DOCS = [
    # 0 honeybees
    "A honeybee colony is organised around a single queen, several hundred drones and tens of "
    "thousands of female worker bees. During the peak of summer a healthy queen can lay up to "
    "2,000 eggs a day. Workers change jobs as they age: young bees clean cells and feed larvae, "
    "while older bees leave the hive to forage for nectar and pollen. Foragers tell their "
    "nestmates where flowers are by performing the waggle dance.",
    # 1 Everest
    "Mount Everest, on the border between Nepal and the Tibet region of China, is the highest "
    "mountain above sea level at 8,849 metres. The first confirmed ascent was made on 29 May 1953 "
    "by Edmund Hillary of New Zealand and Tenzing Norgay, a Sherpa mountaineer from Nepal. Most "
    "climbers today attempt the summit in May, when a short window of calmer jet-stream winds "
    "opens before the monsoon arrives.",
    # 2 photosynthesis
    "Photosynthesis is the process plants, algae and some bacteria use to turn light into "
    "chemical energy. In plants it takes place inside chloroplasts, where the green pigment "
    "chlorophyll absorbs mostly red and blue light. Using that energy, the plant combines carbon "
    "dioxide from the air with water from the soil to build glucose, and it releases oxygen as a "
    "by-product. Nearly all the oxygen in Earth's atmosphere comes from this process.",
    # 3 Great Barrier Reef
    "The Great Barrier Reef is the world's largest coral reef system, made up of almost 3,000 "
    "individual reefs and hundreds of islands. It stretches for about 2,300 kilometres off the "
    "coast of Queensland in north-eastern Australia and can be seen from space. The reef was "
    "added to the UNESCO World Heritage list in 1981. Rising sea temperatures have caused several "
    "mass bleaching events in recent decades.",
    # 4 Python
    "Python is a general-purpose programming language known for its readable syntax and its use "
    "of indentation to mark code blocks. It was created by Guido van Rossum, who began work on it "
    "in the late 1980s and released the first version in 1991. The name comes from the British "
    "comedy group Monty Python rather than the snake. Python is widely used for web development, "
    "data analysis, scripting and machine learning.",
    # 5 coffee
    "Coffee is brewed from the roasted seeds of the Coffea plant. According to popular legend, a "
    "goat herder in Ethiopia noticed his animals became lively after eating the red berries, and "
    "the plant is indeed native to the highlands of Ethiopia. By the fifteenth century coffee was "
    "being grown in Yemen, and coffeehouses soon spread across the Middle East and Europe. The "
    "two most widely grown species are arabica and robusta.",
    # 6 Mars
    "Mars is the fourth planet from the Sun and is often called the Red Planet because iron oxide "
    "dust gives its surface a reddish colour. It has two small moons, Phobos and Deimos. Mars is "
    "home to Olympus Mons, the tallest volcano in the Solar System, which rises about 22 "
    "kilometres above the surrounding plains. A day on Mars, called a sol, lasts about 24 hours "
    "and 39 minutes.",
    # 7 Eiffel Tower
    "The Eiffel Tower stands on the Champ de Mars in Paris. It was designed by the engineering "
    "company of Gustave Eiffel and was completed in 1889 as the entrance arch to that year's "
    "World's Fair. At 330 metres it was the tallest man-made structure in the world until 1930. "
    "The wrought-iron tower is repainted roughly every seven years, a job that needs about 60 "
    "tonnes of paint.",
]

# (query, gold doc index, answers that appear verbatim in the gold doc)
QUERIES = [
    ("How many eggs can a honeybee queen lay in one day?", 0, ["2,000"]),
    ("Who made the first confirmed ascent of Mount Everest together with Edmund Hillary?", 1,
     ["Tenzing Norgay"]),
    ("Which pigment absorbs light during photosynthesis in plants?", 2, ["chlorophyll"]),
    ("Off the coast of which Australian state does the Great Barrier Reef lie?", 3,
     ["Queensland"]),
    ("Who created the Python programming language?", 4, ["Guido van Rossum"]),
    ("In which country is the coffee plant native?", 5, ["Ethiopia"]),
    ("What is the name of the tallest volcano on Mars?", 6, ["Olympus Mons"]),
    ("In what year was the Eiffel Tower completed?", 7, ["1889"]),
]


def _build(dataset: str, tools: list[dict]) -> list[Task]:
    bm25 = BM25(DOCS)
    tasks = []
    for i, (q, gold, answers) in enumerate(QUERIES):
        idx, hit = retrieve_with_gold(bm25, q, gold, TOP_K)
        tasks.append(Task(
            id=f"toy-{i}", dataset=dataset, kind="rag", query=q,
            chunks=[DOCS[j] for j in idx], target_chunk=idx.index(gold),
            answers=list(answers), tools=[dict(t) for t in tools],
            meta={"gold_doc": gold, "retrieved_docs": idx, "gold_retrieved_by_bm25": hit},
        ))
    return tasks


@register_dataset("toy")
def load_toy(limit=None, split=None, **_):
    return select(_build("toy", []), split, limit)


@register_dataset("toy_tools")
def load_toy_tools(limit=None, split=None, **_):
    return select(_build("toy_tools", DEFAULT_RAG_TOOLS), split, limit)
