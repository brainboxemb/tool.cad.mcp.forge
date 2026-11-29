"""Expose task-oriented skills through a thin release-matched adapter."""
from importlib.resources import files
import json
import re

from . import knowledge


_LOCAL_SKILLS = {
    "solidcraft-to-forge": (
        "Understand an existing native SolidCraft design and translate it "
        "into verified Forge Python."
    ),
    "solidcraft-control": (
        "Operate and inspect the running SolidCraft GUI through the "
        "authenticated control channel."
    ),
}

_SOLIDCRAFT_COMMAND_REFERENCE = "docs/reference/solidcraft/0.49.0/commands.md"


def skill_list() -> dict:
    forge = knowledge.forge_index()["skill"]
    rows = [{
        "skill": forge["name"],
        "description": forge["description"],
        "entrypoint": "SKILL.md",
    }]
    rows.extend(
        {
            "skill": name,
            "description": description,
            "entrypoint": "SKILL.md",
        }
        for name, description in _LOCAL_SKILLS.items()
    )
    return {"skills": rows}


def _forge_reference_index() -> dict:
    index = knowledge.forge_index()
    api = knowledge.api_index()
    try:
        root = knowledge.source_root()
    except knowledge.KnowledgeError:
        examples = []
    else:
        examples = [
            f"references/examples/{path.parent.parent.name}.py"
            for path in sorted((root / "models").glob("*/scpf/model.py"))
        ]
    return {
        "forge_version": index["forge_version"],
        "skill": index["skill"],
        "topics": [
            {
                **row,
                "reference": f"references/topics/{row['id']}.md",
            }
            for row in index["topics"]
        ],
        "examples": examples,
        "api_symbols": sorted(
            set(api["exports"]) | set(api["concepts"])
        ),
        "api_fingerprint": api["fingerprint"],
        "api_lookup_pattern": "references/api/<public name>.json",
    }


def _forge_reference(file: str) -> str:
    index = knowledge.forge_index()
    if file == "SKILL.md":
        return knowledge.forge_read(index["skill"]["path"])["content"]
    if file == "references/index.json":
        return json.dumps(_forge_reference_index(), indent=2)
    if match := re.fullmatch(
        r"references/topics/([a-z0-9-]+)\.md",
        file,
    ):
        topic = next(
            (row for row in index["topics"] if row["id"] == match[1]),
            None,
        )
        if topic is None:
            raise knowledge.KnowledgeError(
                "Unknown Forge topic; use references/index.json"
            )
        return knowledge.forge_read(topic["path"])["content"]
    if match := re.fullmatch(
        r"references/examples/([a-zA-Z0-9][a-zA-Z0-9_-]*)\.py",
        file,
    ):
        return knowledge.example_read(match[1])["source"]
    if match := re.fullmatch(
        r"references/api/([A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z][A-Za-z0-9_]*)?)\.json",
        file,
    ):
        return json.dumps(knowledge.api_lookup(match[1]), indent=2)
    raise knowledge.KnowledgeError(
        "Unknown Forge skill reference; use references/index.json"
    )


def skill_reference(skill: str, file: str = "SKILL.md") -> dict:
    if skill == "forge-modeling":
        content = _forge_reference(file)
    elif skill in _LOCAL_SKILLS:
        if file == "SKILL.md":
            content = files("forge_mcp").joinpath(
                "skills", skill, "SKILL.md"
            ).read_text(encoding="utf-8")
        elif (
            skill == "solidcraft-control"
            and file == "references/solidcraft-commands.md"
        ):
            root = knowledge.source_root()
            content = knowledge._read(
                root,
                root / _SOLIDCRAFT_COMMAND_REFERENCE,
            )
        else:
            raise knowledge.KnowledgeError(
                "Unknown local skill reference"
            )
    else:
        raise knowledge.KnowledgeError("Unknown skill; call skill_list")
    return {
        "skill": skill,
        "file": file,
        "forge_version": knowledge.FORGE_VERSION,
        "content": content,
    }
