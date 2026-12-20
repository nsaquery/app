# Agent Definitions — Federal No Surprises Act Query Project

This file maintains persistent agent definitions, responsibilities, model configurations, and project instructions. It allows new sessions, agents, and models to resume work without relying on conversation history.

## Nine Specialized Agents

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
| `research_policy_innovation_agent` | Research and policy innovation: literature review, research questions, feature proposals, gap analysis, dataset/crosswalk assessment, and feasibility evaluation | `openrouter/openrouter/free` | subagent |

## Research and Policy Innovation Agent — Persistent Records

The `research_policy_innovation_agent` maintains four persistent project files in the repository root:

- **RESEARCH_LITERATURE.md** — catalogued review of published research, government reports, working papers, investigative journalism, and competing analytical platforms
- **RESEARCH_QUESTIONS.md** — curated, prioritized research questions with rationale and suggested methods
- **FEATURE_PROPOSALS.md** — feature proposals with status (DRAFT → AWAITING APPROVAL → APPROVED → IMPLEMENTED → VERIFIED), rationale, feasibility, cost, and approval record
- **RESEARCH_GAPS.md** — identified analytical gaps, missing datasets/crosswalks, and replication/extension opportunities

## Feature Approval Workflow (Human Approval Required)

Any substantive website feature proposal (new report, filter, statistic, visualization, dataset integration, or grouping capability) requires human approval before implementation:

1. `research_policy_innovation_agent` drafts a proposal in FEATURE_PROPOSALS.md with status `AWAITING APPROVAL`.
2. The project coordinator presents the proposal to the human reviewer.
3. Only after the human records explicit approval in FEATURE_PROPOSALS.md (status `APPROVED`) may the coordinator delegate implementation to `application_developer` and/or `data_engineer`.
4. Implementation status returns to FEATURE_PROPOSALS.md (`IMPLEMENTED`, then `VERIFIED` after audit/QA).

No development agent implements a substantive feature without recorded human approval. Flexible, user-configurable analytical capabilities are prioritized over narrowly predefined reports. Statistical anomalies must never be presented as evidence of misconduct; suspected reporting errors are labeled as suspected errors only.

## Agent Permission Configuration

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

## Version Control Policy

- Commit messages must be descriptive (imperative mood, e.g., "Add ingestion pipeline with staging/promotion").
- Regular pushes after meaningful milestones; never push experimental work directly to main.
- Use separate branches for experimental work (e.g., `feature/*`, `experiment/*`); merge to main only after review/validation.
- Explicit human approval required before public deployment or any paid resource usage.

---

**File location:** `/workspaces/app/AGENTS.md`
**Last updated:** 2026-12-20
**Version:** 1.2