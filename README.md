# Forge MCP

Vendor-neutral local MCP server for AI-assisted Python Forge CAD authoring with SolidCraft inspection, rendering and verification.

The qualified local path uses FastMCP 2.14.7, Forge/SCPF 0.29.0 and SolidCraft 0.50.0. The server is AI-client independent; stdio is the normal local transport.

## Documentation

- [Developer manual](docs/developer-manual.md): local VS Code development, scripts, tests and release.
- [Managed workspace user manual](https://github.com/brainboxemb/template.cad.mcp.workspace/blob/main/docs/manual.md): normal installation and CAD usage.
- [Documentation map](docs/README.md).

## Local setup

For a copy-ready Windows walkthrough using VS Code Copilot and Conda, see [Windows + VS Code + Conda local setup](docs/windows-vscode-conda.md).

Create one Python environment containing this package and the exact supported Forge library, and keep the matching Forge checkout available for version-matched skills/references:

```sh
git clone https://github.com/brainboxemb/lib.py.solidcraft.forge.git forge-release
git -C forge-release checkout --detach v0.29.0
python -m pip install ./forge-release/cadlib
python -m pip install .
```

SolidCraft 0.50.0 must be installed locally. It may be on PATH or supplied explicitly with `--solidcraft-cli`.

Check the complete environment without executing CAD:

```sh
forge-cad-mcp doctor \
  --cad-library /absolute/path/to/cad-library \
  --model-root models/assemblies/simple_mft_assembly \
  --forge-source /absolute/path/to/forge-release \
  --solidcraft-cli /absolute/path/to/solidcraft-cli
```

The command returns JSON and exits successfully only when the workspace, exact Forge release and SolidCraft 0.50.0 are ready.

## MCP client configuration

Use the same stdio server from VS Code, Claude, Codex or another MCP client. Adapt only the client's outer configuration key:

```json
{
  "command": "/absolute/path/to/venv/bin/forge-cad-mcp",
  "args": [
    "--cad-library", "/absolute/path/to/cad-library",
    "--model-root", "models/assemblies/simple_mft_assembly",
    "--forge-source", "/absolute/path/to/forge-release",
    "--solidcraft-cli", "/absolute/path/to/solidcraft-cli"
  ]
}
```

Windows uses the same arguments; point `command` at the environment's `Scripts\\forge-cad-mcp.exe` and use absolute Windows paths.

Environment variables remain supported as alternatives:

- `CAD_LIBRARY_ROOT`
- `CAD_MODEL_ROOT`
- `FORGE_WORKSPACE_ROOT` (standalone fallback)
- `FORGE_SOURCE_ROOT`
- `SOLIDCRAFT_CLI`

Command-line values take precedence for the current server process.

## Skills

Call `skill_list`, then read the relevant `SKILL.md` using `skill_reference`.

- `forge-modeling` — create or edit maintainable Python Forge models.
- `solidcraft-control` — live execution, inspection and rendering.
- `solidcraft-to-forge` — understand an existing native SolidCraft design and translate it into verified Forge Python.

The `forge-modeling` skill, focused authoring topics and exact API lookup are supplied by the installed Forge 0.29.0 release. Qualified repository examples remain available from the matching checkout. After local setup, model iteration does not require GitHub calls.

## Local authoring loop

The MCP provides bounded tools for source and CAD work:

```text
workspace_list/read/write
        |
        v
forge_compile
        |
        v
solidcraft_replay
        |
        +--> solidcraft_analyze / solidcraft_evaluate
        +--> solidcraft_components
        +--> solidcraft_snapshot -> PNG to the AI
```

For an existing design:

```text
existing .sc -> model_input_summary / solidcraft_analyze
             -> skill: solidcraft-to-forge
             -> Python Forge source
             -> forge_compile -> solidcraft_replay
             -> analyze + render original and candidate
```

Native `.sc` is an engine-owned artifact and is not exposed as raw text. Optional JSON is classified before use. The MCP does not expose arbitrary shell execution. Trusted local stdio provides bounded live engine control through solidcraft_live_execute; Forge remains the geometry authoring route.

## Transport boundary

Local stdio enables workspace writes, Python model compilation and SolidCraft execution.

Streamable HTTP is still a loopback development transport:

```sh
forge-cad-mcp --transport http --port 8000
```

HTTP remains read-only for workspace/execution until authentication, isolated workspaces and sandboxed generated-Python execution are implemented. No separate MCP Docker image is required for local use.

## Development

```sh
python -m pip install -e '.[test]' ./forge-release/cadlib
FORGE_SOURCE_ROOT="$PWD/forge-release" python -m pytest -q tests
```

CI reuses `ghcr.io/brainboxemb/cad-solidcraft:v0.3.8` for real SolidCraft 0.50.0 acceptance rather than publishing another runtime image.

Releases are published from qualified stable `main` through the governed
procedure in [docs/release.md](docs/release.md); normal release tags are not
created manually.

See `docs/plan.md` for unfinished work.


For catalog work, bind one exact model owner with `--cad-library` plus
`--model-root`. The MCP never chooses a target model from the catalog itself.
All workspace, build and runtime paths are bounded to that owner folder.

Assemblies/subassemblies can reuse components from the same CAD-library checkout. The target owner stays the only writable workspace; exact dependency owners can be inspected read-only with `catalog_dependency_list(owner)` and `catalog_dependency_read(owner, path)`. Forge itself resolves existing `from models...` imports from a source below the catalog's `models/` tree, so MCP does not invent a second component-loading mechanism.
