# Research Sources

These files are local captures used to compare Codex and Claude plugin capabilities for the Code Hygiene prototype.

## Codex

Source: official Codex manual fetched with the local OpenAI docs helper from `https://developers.openai.com/codex/codex-manual.md`.

Local excerpts:

- `codex/codex-manual.outline.md`
- `codex/build-plugins.md`
- `codex/hooks.md`
- `codex/skills.md`
- `codex/config-hooks.md`

Useful findings:

- Codex plugins are installable bundles for skills, MCP servers, hooks, and marketplace distribution.
- Codex skills use progressive disclosure and can include supporting references, scripts, and agent metadata.
- Codex hooks can be bundled with plugins. For this prototype, command hooks are the practical path.
- Current Codex hook behavior is strict enough that `hooks/hooks.json` should keep a root object containing only `hooks`.

## Claude Code

Source: official Claude Code docs under `https://code.claude.com/docs/en/`.

Local captures:

- `claude/claude_code_docs_map.md`
- `claude/features-overview.md`
- `claude/plugins.md`
- `claude/plugins-reference.md`
- `claude/plugin-marketplaces.md`
- `claude/hooks.md`
- `claude/hooks-guide.md`
- `claude/workflows.md`
- `claude/agents.md`
- `claude/agent-sdk-subagents.md`
- `claude/skills.md`
- `claude/sub-agents.md`
- `claude/agent-sdk-plugins.md`
- `claude/costs.md`
- `claude/settings.md`

Useful findings:

- Claude plugins can bundle skills, commands, agents, hooks, MCP servers, and related assets.
- Claude hooks cover a broader lifecycle and support richer handler styles than the current practical Codex path.
- Claude skills and subagents are useful for isolating larger context from the main session.
- Claude dynamic workflows are relevant for Code Hygiene at scale because they move orchestration into a script and coordinate many subagents while keeping intermediate output out of the main conversation.
- Claude docs explicitly frame hooks as useful for preprocessing and reducing context exposure.

## Prior Art

Local repos:

- `../claude-plugins-official/plugins/code-simplifier`
- `../ponytail`

Useful findings:

- Anthropic's official `code-simplifier` plugin is intentionally small: one focused agent prompt.
- Ponytail is a richer plugin example with Codex and Claude manifests, hooks, skills, commands, marketplace metadata, MCP pieces, benchmarks, and docs.
- Ponytail's over-engineering framing maps well to smell rule families such as delete, reuse, standard library, native feature, dependency, YAGNI, and shrink.
