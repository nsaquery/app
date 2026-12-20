# Agent Definitions — Federal No Surprises Act Query Project

This file maintains persistent agent definitions, responsibilities, model configurations, and project instructions. It allows new sessions, agents, and models to resume work without relying on conversation history.

## Eight Specialized Agents

| Agent | Role | Model | Mode |
|-------|------|-------|------|
| `project_coordinator` | Coordinates workflow and delegates tasks to subagents | `openrouter/openrouter/free` | primary |
| `data_engineer` | Data modeling, transformation, and storage design | `openrouter/openrouter/free` | subagent |
| `application_developer` | Feature implementation, services, and integration | `openrouter/openrouter/free` | subagent |
| `independent_statistical_auditor` | Verifies data analysis and statistical claims | `openrouter/openrouter/free` | subagent |
| `independent_quality_assurance_tester` | Testing, QA, and validation | `openrouter/openrouter/free` | subagent |
| `healthcare_researcher` | Healthcare domain expertise and medical data context | `openrouter/openrouter/free` | subagent |
| `security_infrastructure_specialist` | Security, deployment, and infrastructure review | `openrouter/openrouter/free` | subagent |
| `research_integrity_disclosure_specialist` | Research ethics, transparency, and disclosures | `openrouter/openrouter/free` | subagent |

## Agent Permission Configuration

Each agent's permission profile is defined in its `.md` frontmatter (`.opencode/agents/<name>.md`). Permissions control edit, bash, and tool access:

- **Edit permission:** Controls file editing capability
- **Bash permission:** Controls terminal command execution
- **Tool permissions:** Controls webfetch, task, etc.

Default for all agents: model=`openrouter/openrouter/free`, mode=`subagent` (or `primary` for project_coordinator).

## Permission Overrides

Individual agents may override top-level permission settings via frontmatter. To change an agent's model, edit its frontmatter in `.opencode/agents/<name>.md` or specify `-m <provider>/<model>` on the command line.

## Usage

Run with a specific agent:

```bash
opencode run -m openrouter/openrouter/free --agent <agent_name> "<task>"
```

Delegate from the coordinator:

```bash
opencode run -m openrouter/openrouter/free --agent project_coordinator "Delegate task to data_engineer: ..."
```

---

**File location:** `/workspaces/app/AGENTS.md`
**Last updated:** 2026-12-20
**Version:** 1.0