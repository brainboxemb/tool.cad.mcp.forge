"""Thin access to Forge-owned authoring knowledge plus optional checkout examples."""
from importlib import metadata
import os
from pathlib import Path
import subprocess

from scpf.agent import knowledge as forge_knowledge


FORGE_VERSION = forge_knowledge.index()["forge_version"]
FORGE_REF = f"v{FORGE_VERSION}"
KnowledgeError = forge_knowledge.KnowledgeError


def forge_index() -> dict:
    """Return packaged Forge agent-knowledge discovery."""
    return forge_knowledge.index()


def forge_read(path: str) -> dict:
    """Read one packaged Forge-owned skill/topic."""
    return forge_knowledge.read(path)


def api_index() -> dict:
    """Return Forge-owned reviewed API discovery."""
    return forge_knowledge.api_index()


def api_lookup(name: str) -> dict:
    """Return one Forge-owned exact reviewed API contract."""
    return forge_knowledge.api_lookup(name)


def _git(root: Path, *args: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise KnowledgeError("Cannot validate local Forge checkout") from exc


def source_root() -> Path:
    """Return the optional checkout matching the installed Forge release."""
    configured = os.environ.get("FORGE_SOURCE_ROOT")
    if not configured:
        raise KnowledgeError(
            "Set FORGE_SOURCE_ROOT when checkout-backed examples or doctor "
            "validation are required"
        )
    root = Path(configured).resolve()
    if not root.is_dir():
        raise KnowledgeError("Configured Forge source checkout does not exist")
    try:
        installed = metadata.version("scpf")
    except metadata.PackageNotFoundError as exc:
        raise KnowledgeError("Install the supported scpf release") from exc
    if installed != FORGE_VERSION:
        raise KnowledgeError(
            f"Forge checkout support requires installed scpf {FORGE_VERSION}"
        )
    return root


def validate_source_root() -> Path:
    """Validate exact Forge tag and clean checkout for the explicit doctor gate."""
    root = source_root()
    head = _git(root, "rev-parse", "HEAD")
    tagged = _git(root, "rev-list", "-n", "1", FORGE_REF)
    if head != tagged:
        raise KnowledgeError(
            f"Forge checkout must resolve from exact tag {FORGE_REF}"
        )
    if _git(root, "status", "--porcelain", "--untracked-files=no"):
        raise KnowledgeError("Forge source checkout has tracked modifications")
    return root


def _read(root: Path, path: Path) -> str:
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        raise KnowledgeError("Knowledge path escapes Forge checkout")
    return resolved.read_text(encoding="utf-8")


def example_read(model: str) -> dict:
    """Read one optional qualified example from the exact Forge checkout."""
    root = source_root()
    path = root / "models" / model / "scpf" / "model.py"
    if not path.is_file():
        raise KnowledgeError("Unknown Forge example")
    code = _read(root, path)
    if len(code) > 40000:
        raise KnowledgeError("Example exceeds the current tool response limit")
    return {
        "forge_version": FORGE_VERSION,
        "path": str(path.relative_to(root)),
        "source": code,
    }
