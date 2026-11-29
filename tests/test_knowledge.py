import asyncio
import json
import os
import re

from fastmcp import Client
import pytest

from forge_mcp import knowledge, skills
from forge_mcp.server import mcp
from scpf import run_script


def test_skill_entrypoints_use_packaged_forge_without_checkout(monkeypatch):
    monkeypatch.delenv("FORGE_SOURCE_ROOT", raising=False)

    async def run():
        async with Client(mcp) as client:
            listed = await client.call_tool("skill_list", {})
            assert {s["skill"] for s in listed.data["skills"]} == {
                "forge-modeling",
                "solidcraft-to-forge",
                "solidcraft-control",
            }

            modeling = await client.call_tool(
                "skill_reference",
                {"skill": "forge-modeling", "file": "SKILL.md"},
            )
            assert not modeling.is_error
            assert modeling.data["forge_version"] == "0.29.0"
            assert modeling.data["content"].startswith("---")
            assert "# Forge modeling" in modeling.data["content"]
            assert "Do **not** load the entire API" in modeling.data["content"]

            index_result = await client.call_tool(
                "skill_reference",
                {"skill": "forge-modeling", "file": "references/index.json"},
            )
            index = json.loads(index_result.data["content"])
            assert index["forge_version"] == "0.29.0"
            assert index["examples"] == []
            assert {
                row["id"] for row in index["topics"]
            } >= {"geometry", "sketches", "assemblies", "sheet-metal"}
            assert "Occurrence" in index["api_symbols"]
            assert "Assembly" in index["api_symbols"]

            topic = await client.call_tool(
                "skill_reference",
                {
                    "skill": "forge-modeling",
                    "file": "references/topics/assemblies.md",
                },
            )
            assert "# Components and assemblies" in topic.data["content"]

            occurrence = await client.call_tool(
                "skill_reference",
                {
                    "skill": "forge-modeling",
                    "file": "references/api/Occurrence.attach.json",
                },
            )
            occurrence_api = json.loads(occurrence.data["content"])
            assert occurrence_api["name"] == "Occurrence.attach"
            assert "target" in occurrence_api["signature"]
            assert "as_built" in occurrence_api["signature"]

            assembly = await client.call_tool(
                "skill_reference",
                {
                    "skill": "forge-modeling",
                    "file": "references/api/Assembly.with_anchor.json",
                },
            )
            assembly_api = json.loads(assembly.data["content"])
            assert assembly_api["name"] == "Assembly.with_anchor"
            assert "reference" in assembly_api["signature"]

            for local in ("solidcraft-to-forge", "solidcraft-control"):
                result = await client.call_tool(
                    "skill_reference",
                    {"skill": local, "file": "SKILL.md"},
                )
                assert result.data["content"].startswith("---")

            with pytest.raises(Exception, match="Unknown Forge skill reference"):
                await client.call_tool(
                    "skill_reference",
                    {"skill": "forge-modeling", "file": "references/api.md"},
                )

    asyncio.run(run())


def test_real_forge_checkout_examples_remain_optional():
    if not os.environ.get("FORGE_SOURCE_ROOT"):
        pytest.fail("Real Forge checkout is required for CI acceptance")

    async def run():
        async with Client(mcp) as client:
            index_result = await client.call_tool(
                "skill_reference",
                {"skill": "forge-modeling", "file": "references/index.json"},
            )
            index = json.loads(index_result.data["content"])
            assert "references/examples/simple-box.py" in index["examples"]

            example = await client.call_tool(
                "skill_reference",
                {
                    "skill": "forge-modeling",
                    "file": "references/examples/simple-box.py",
                },
            )
            assert example.data["forge_version"] == "0.29.0"
            assert "class SimpleBox" in example.data["content"]

    asyncio.run(run())


def test_packaged_forge_knowledge_does_not_run_git(monkeypatch):
    monkeypatch.setattr(
        knowledge,
        "_git",
        lambda *args, **kwargs: pytest.fail(
            "packaged Forge knowledge must not run Git validation"
        ),
    )

    async def run():
        async with Client(mcp) as client:
            requests = (
                ("SKILL.md", "# Forge modeling"),
                ("references/index.json", '"forge_version": "0.29.0"'),
                ("references/topics/features.md", "# Features and native history"),
                ("references/api/Shape.fillet.json", '"name": "Shape.fillet"'),
            )
            for file, expected in requests:
                result = await client.call_tool(
                    "skill_reference",
                    {"skill": "forge-modeling", "file": file},
                )
                assert not result.is_error
                assert expected in result.data["content"]

    asyncio.run(run())


def test_forge_modeling_packaged_example_compiles(tmp_path):
    content = skills.skill_reference("forge-modeling", "SKILL.md")["content"]
    examples = re.findall(r"```python\n(.*?)\n```", content, flags=re.DOTALL)
    assert len(examples) == 1

    path = tmp_path / "skill-example.py"
    path.write_text(examples[0] + "\n", encoding="utf-8")
    document = run_script(path)
    commands = document["commands"]
    assert commands
    assert any(row["command"] == "parameters.add" for row in commands)


def test_forge_api_adapter_is_thin_and_concept_aware():
    assert knowledge.FORGE_VERSION == "0.29.0"
    assert knowledge.FORGE_REF == "v0.29.0"
    index = knowledge.api_index()
    assert "Occurrence" in index["concepts"]
    assert "Assembly" in index["concepts"]

    occurrence = knowledge.api_lookup("Occurrence.attach")
    assert occurrence["topic"] == "assemblies"
    assert "target" in occurrence["signature"]

    with pytest.raises(knowledge.KnowledgeError):
        knowledge.api_lookup("ModelInstance.attach")
