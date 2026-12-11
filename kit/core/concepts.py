"""Card C26 concepts: the main concepts in each document, from the agent. See BACKLOG.md.

The concepts are in data/concepts.json:
    {"documents": {"<doc id>": {"path": "...", "concepts": [...], "error": "..." or null}}}
Each concept is {"name": "...", "description": "...", "passages": ["<doc id>:<index>", ...]}.
A name is in lower case, with no spaces at the start or the end.
The key is the document id, so the concepts come back when the user adds the same file again.
"""

from __future__ import annotations

import json
import re

from kit.core import library, store
from kit.core.agent import AgentError, run_agent

NAME = "concepts"
MAX_PASSAGES = 40
MIN_CONCEPTS = 3
MAX_CONCEPTS = 10

INSTRUCTIONS = (
    f"Find the {MIN_CONCEPTS} to {MAX_CONCEPTS} main concepts in the document below. "
    "Give each concept a short name, as it is written in the document, and a one-sentence description. "
    f"Reply with only a JSON list of {MIN_CONCEPTS} to {MAX_CONCEPTS} objects, with no other text, in this format: "
    '[{"name": "...", "description": "..."}]'
)

_FENCE = re.compile(r"^```[a-zA-Z]*\s*\n(.*?)\n?```$", re.DOTALL)


class ConceptsError(Exception):
    """The agent reply is not valid concepts JSON."""


def _load(data_dir) -> dict:
    data = store.load(data_dir, NAME, {"documents": {}})
    data.setdefault("documents", {})
    return data


def normalise(name: str) -> str:
    """The name in lower case, with no spaces at the start or the end."""
    return name.strip().lower()


def passage_id(doc_id: str, index: int) -> str:
    """The id of a passage, the same as card C11: "<doc id>:<index>"."""
    return f"{doc_id}:{index}"


def build_prompt(document: dict) -> str:
    """The prompt: the instructions, the title and the first MAX_PASSAGES passages."""
    passages = "\n\n".join(document.get("passages", [])[:MAX_PASSAGES])
    return f"{INSTRUCTIONS}\n\nTitle: {document['title']}\n\nDocument:\n\n{passages}\n"


def parse_reply(reply: str) -> list[dict]:
    """The concepts in the agent reply, as [{"name", "description"}], with a maximum of MAX_CONCEPTS.

    The reply is a JSON list of {"name", "description"} objects, or an object with a "concepts" list.
    A markdown code fence around the JSON is permitted. Concepts with the same name are one concept.
    The first description of a name is kept. Any other reply, or a reply with no concepts, raises ConceptsError.
    """
    text = reply.strip()
    fence = _FENCE.match(text)
    if fence:
        text = fence.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ConceptsError(f"The agent reply is not valid JSON: {error}") from error
    if isinstance(data, dict):
        data = data.get("concepts")
    if not isinstance(data, list):
        raise ConceptsError("The agent reply is not a list of concepts.")

    concepts: dict[str, dict] = {}
    for item in data:
        if not isinstance(item, dict):
            raise ConceptsError("Each concept in the agent reply must be an object.")
        name, description = item.get("name"), item.get("description", "")
        if not isinstance(name, str) or not normalise(name):
            raise ConceptsError('Each concept in the agent reply must have a "name" as text.')
        if not isinstance(description, str):
            raise ConceptsError('The "description" of a concept must be text.')
        key = normalise(name)
        if key not in concepts:
            concepts[key] = {"name": key, "description": description.strip()}
        elif not concepts[key]["description"]:
            concepts[key]["description"] = description.strip()
    if not concepts:
        raise ConceptsError("The agent reply has no concepts.")
    return list(concepts.values())[:MAX_CONCEPTS]


def passages_with(document: dict, name: str) -> list[str]:
    """The ids of the passages in the document that contain the name, in any case."""
    needle = normalise(name)
    return [
        passage_id(document["id"], index)
        for index, passage in enumerate(document.get("passages", []))
        if needle in passage.lower()
    ]


def get(data_dir, doc_id: str) -> list[dict] | None:
    """The kept concepts of the document, or None."""
    entry = _load(data_dir)["documents"].get(doc_id)
    return entry.get("concepts") if entry else None


def _record(data_dir, document: dict, concepts: list[dict] | None, error: str | None) -> None:
    data = _load(data_dir)
    entry = data["documents"].setdefault(document["id"], {"concepts": None})
    entry["path"] = document["path"]
    if concepts is not None:
        entry["concepts"] = concepts
    entry["error"] = error
    store.save(data_dir, NAME, data)


def extract(config, document: dict) -> str | None:
    """Get the concepts of one document from the agent and keep them. Return None, or the error message.

    If the agent fails or the reply is not valid, the app records the error and keeps the old concepts.
    """
    try:
        found = parse_reply(run_agent(config, build_prompt(document)))
    except (AgentError, ConceptsError) as failure:
        _record(config.data_dir, document, None, str(failure))
        return str(failure)
    concepts = [{**concept, "passages": passages_with(document, concept["name"])} for concept in found]
    _record(config.data_dir, document, concepts, None)
    return None


def extract_all(config) -> dict[str, str]:
    """Get the concepts of each document in the library. Return {doc id: error message} for the failures.

    An error for one document does not stop the work on the next document.
    """
    errors = {}
    for document in library.list_all(config.data_dir):
        error = extract(config, document)
        if error is not None:
            errors[document["id"]] = error
    return errors


def errors(data_dir) -> dict[str, str]:
    """{doc id: error message} for each document in the library that has an error."""
    entries = _load(data_dir)["documents"]
    return {
        doc["id"]: entries[doc["id"]]["error"]
        for doc in library.list_all(data_dir)
        if entries.get(doc["id"], {}).get("error")
    }


def all_concepts(data_dir) -> list[dict]:
    """Each concept of the documents in the library, as one concept for each name.

    Each item is {"name", "description", "documents": [doc id, ...], "passages": [passage id, ...]}.
    The order is the document count, largest first, then the name.
    A document that is not in the library does not count.
    """
    entries = _load(data_dir)["documents"]
    merged: dict[str, dict] = {}
    for doc in library.list_all(data_dir):
        for concept in (entries.get(doc["id"]) or {}).get("concepts") or []:
            item = merged.setdefault(
                concept["name"], {"name": concept["name"], "description": "", "documents": [], "passages": []}
            )
            if not item["description"]:
                item["description"] = concept.get("description", "")
            if doc["id"] not in item["documents"]:
                item["documents"].append(doc["id"])
            item["passages"].extend(p for p in concept.get("passages", []) if p not in item["passages"])
    return sorted(merged.values(), key=lambda item: (-len(item["documents"]), item["name"]))
