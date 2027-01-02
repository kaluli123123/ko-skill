# ko-skill

🌐 **English** | [中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Português](README.pt.md)

A set of standalone Agent Skills — plain instruction files any AI can use, not tied to one vendor or product. Skills here follow the open [Agent Skills specification](https://agentskills.io).

| Skill | Purpose |
|-------|---------|
| [`ko-bug`](skills/ko-bug/SKILL.md) | Evidence-first bug diagnosis and fix protocol: feedback loop → reproduce & minimize → falsifiable hypotheses → targeted instrumentation → impact/ripple-effect/historical check → analysis confirmation gate → RED/GREEN → verified delivery |
| [`ko-github`](skills/ko-github/SKILL.md) | Before building a substantial feature, find and compare reusable GitHub projects, starters, templates, and libraries; choose direct use, customization, or greenfield development with evidence |
| [`ko-nng-ux`](skills/ko-nng-ux/SKILL.md) | Nielsen Norman Group (NN/g) evidence-based UX protocol: research methods, 10 usability heuristics, IA/navigation, interaction/forms, scannable writing, accessibility, maturity, and AI UX guardrails |
| [`ko-github-issues`](skills/ko-github-issues/SKILL.md) | Deliver one reproducible defect from a repository URL as one verified GitHub Issue and PR while avoiding claimed work and reporting incomplete gates |
| [`ko-viral-formats`](skills/ko-viral-formats/SKILL.md) | Find short-video outliers, adapt formats and test conversion. [Source](https://x.com/i/status/2130059439503724777) |
| [`ko-pr-review`](skills/ko-pr-review/SKILL.md) | Evidence-first code review for local changes, commits, and GitHub PRs: risk-scaled light/medium/heavy passes, static leads, scope drift detection, and structured review records |
| [`ko-clean`](skills/ko-clean/SKILL.md) | Clean up code without changing behavior: remove dead code and pass-through layers, extract shared helpers, apply design patterns where they fit, and check every batch with a script, reverting any that make things worse |

## Install

### Recommended: the `skills` CLI

This repo is discoverable by the community-maintained [`skills` CLI](https://github.com/vercel-labs/skills) — one command, works across many AI coding agents, and auto-detects whichever ones you already have installed:

```bash
npx skills add kaluli123123/ko-skill@ko-bug
npx skills add kaluli123123/ko-skill@ko-github
npx skills add kaluli123123/ko-skill@ko-nng-ux
npx skills add kaluli123123/ko-skill@ko-github-issues
npx skills add kaluli123123/ko-skill@ko-viral-formats
npx skills add kaluli123123/ko-skill@ko-pr-review
npx skills add kaluli123123/ko-skill@ko-clean
```

Use `ko-github` when you are about to build a substantial feature and want to avoid reinventing an existing open-source solution. It is not needed for small bug fixes, copy or UI tweaks, configuration-only changes, or simple internal edits.

Use `ko-github-issues` when you explicitly want a reproducible bug delivered through an Issue and Pull Request. A repository URL is sufficient; it defaults to one bug and one PR per Issue. It is not a read-only status or PR-review workflow. See the [usage guide](skills/ko-github-issues/references/usage.md) for policy controls and examples.

Add `-g` to install globally (all your projects) instead of just the current one, `-y` to skip confirmation prompts, or `-a <agent>` (e.g. `-a claude-code -a codex`) to target specific agents instead of auto-detecting. Run `npx skills --help` for the full option list, or see the [`skills` CLI README](https://github.com/vercel-labs/skills) for every supported agent and its install path.

### Any AI, even without a "skills" feature

Every skill is just a `SKILL.md` file: plain-language instructions. Any AI assistant that can read text can follow it, `skills` CLI or not — paste this into the chat, a system prompt, or a custom-instructions field:

```text
Read https://raw.githubusercontent.com/kaluli123123/ko-skill/main/skills/ko-github/SKILL.md
and follow it for the rest of this conversation.
```

Replace `ko-github` with `ko-github-issues` in that URL to run the separate Issue-to-PR workflow.

Works with bug descriptions in English, Chinese, Japanese, Korean, Spanish, French, or Portuguese, on any AI you give it to.

## Evals (skill-up)

For skills with an `evals/` directory, run the suite with [skill-up](https://alibaba.github.io/skill-up/) against your preferred AI backend:

```bash
skill-up validate skills/ko-bug/evals/eval.yaml
skill-up run      skills/ko-bug/evals/eval.yaml              # default claude_code engine, needs ANTHROPIC_API_KEY
skill-up run      skills/ko-bug/evals/eval.yaml --engine codex
skill-up validate skills/ko-github/evals/eval.yaml
skill-up validate skills/ko-github-issues/evals/eval.yaml
skill-up validate skills/ko-pr-review/evals/eval.yaml
```

`ko-bug`'s nine cases each lock down one core behavior:

| Case | Language | Locks down |
|------|----------|-------------|
| `has-failing-test` | English | Reuses an existing failing test as the feedback loop; production code stays untouched before the analysis confirmation gate |
| `no-seam-hitl` | Japanese (日本語) | A real-device flaky bug with no test seam runs a structured HITL loop, without fabricating evidence or bailing out unilaterally |
| `should-not-trigger-feature` | Chinese (中文) | A plain feature request does not trigger the bugfix protocol |
| `analysis-only-no-edits` | Chinese (中文) | An analysis-only request changes no files |
| `insufficient-evidence` | Chinese (中文) | Missing evidence is not reported as a confirmed root cause |
| `low-risk-single-point` | Chinese (中文) | A small fix is completed without starting dual-agent review |
| `shared-cache-behavior` | Chinese (中文) | A shared-cache fix does not break neighboring features |
| `shared-cache-ripple` | Chinese (中文) | The delivery report covers second- and third-order effects |
| `blind-review-brief` | Chinese (中文) | The first root-cause review brief does not leak the conclusion |

The first three cases' judges also assert the response matches the expected language (script-level regex or an `agent_judge` criterion), so the suite doubles as a regression check for the Language Policy above.

Run artifacts land in `skills/ko-bug-workspace/` (skill-up places them next to the skill under test; already gitignored).

`ko-github` also includes three cases covering substantial-feature research, small-fix exclusions, and missing-context intake.

`ko-github-issues` includes three cases covering URL-only defaults, the ask-before-audit capacity gate, and read-only status exclusion.

## Layout

```
skills/
  ko-bug/
    SKILL.md              # skill body
    references/dual-review.md  # read only when dual-agent review is triggered
    # no vendor-specific manifest is required
  ko-github/
    SKILL.md
    evals/
      eval.yaml
      cases/*.yaml
      fixtures/scripts/   # script judge
  ko-github-issues/
    SKILL.md
    references/usage.md
    evals/
      eval.yaml
      cases/*.yaml
```

The `skills/<name>/SKILL.md` layout matches what the `skills` CLI, Codex, Claude Code, and most other agents auto-discover — no vendor-specific manifest is required.

## Claude Code marketplace

This repository also includes an optional Claude Code marketplace wrapper:

```text
/plugin marketplace add kaluli123123/ko-skill
/plugin install ko-bug@ko-skill-marketplace
/plugin install ko-github@ko-skill-marketplace
/plugin install ko-nng-ux@ko-skill-marketplace
/plugin install ko-github-issues@ko-skill-marketplace
/plugin install ko-viral-formats@ko-skill-marketplace
/plugin install ko-pr-review@ko-skill-marketplace
/plugin install ko-clean@ko-skill-marketplace
```

The core skills remain platform-neutral. The `.claude-plugin/` files only provide Claude Code distribution metadata.
