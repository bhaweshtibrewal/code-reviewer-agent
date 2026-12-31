<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.png">
  <img src="assets/header-light.png" alt="Code Reviewer Agent: Your coding agent says it is done. See what the change quietly took away. A free, open-source AI agent by Bhawesh Tibrewal." width="100%">
</picture>

# Code Reviewer: an honest second opinion before you merge

AI agent skill for Claude, ChatGPT and Gemini. Works in Claude Code, Codex, Cursor and GitHub Copilot too.

<h3>Your coding agent says it is done. See what the change quietly took away.</h3>

<a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-licence-dark.svg"><img src="assets/badge-licence-light.svg" alt="Licence: APACHE-2.0" height="30"></picture></a> <a href="CHANGELOG.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-version-dark.svg"><img src="assets/badge-version-light.svg" alt="Version: 0.5.3" height="30"></picture></a> <a href="https://www.npmjs.com/package/bhaweshtibrewal-crew"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-mcp-dark.svg"><img src="assets/badge-mcp-light.svg" alt="Mcp: ON NPM" height="30"></picture></a> <a href="https://bhaweshtibrewal.com/ai-agents/code-reviewer-agent/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-site-dark.svg"><img src="assets/badge-site-light.svg" alt="Website of the crew" height="30"></picture></a>

<h3><a href="#quick-install">Install</a> &nbsp;·&nbsp; <a href="https://github.com/bhaweshtibrewal/ai-agents">The whole AI crew</a></h3>

<p><picture><source media="(max-width: 600px)" srcset="assets/demo-phone.svg"><img src="assets/demo.svg" alt="A captured run of what_went_missing.py: one test is gone, one asks for less, a sign-in check is gone and a discount limit went from 20 to 80." width="100%"></picture></p>

</div>

Runs one independent read-only review of a diff with severity-tagged FILE:LINE findings, adds specialist checks only when the change hits a risky area and allows at most one fix round.

It works in any agent that loads the open Agent Skills format: Claude Code and the Claude apps, ChatGPT, Gemini, Codex, Cursor, GitHub Copilot and local agents (see [Use it with](#use-it-with)). An `AGENTS.md` copy covers other coding agents.

## What it does

<h3>Specialists join only when needed</h3>

<img align="right" src="assets/row-1.svg" alt="Specialists join only when needed: a captured run" width="470">

It reads the changed lines and names the extra reviewers, so a small change gets no extra process.

<br clear="all">

<h3>Findings that cannot be vague</h3>

<img align="right" src="assets/row-2.svg" alt="Findings that cannot be vague: quoted from the worked example" width="470">

A finding must give file and line, a severity, the problem and the fix. The check refuses a line that does not.

<br clear="all">

<h3>One open Critical stops the merge</h3>

<img align="right" src="assets/row-3.svg" alt="One open Critical stops the merge: a captured run" width="470">

The findings file is checked line by line and ends in one of three verdicts: safe, needs the owner's yes or blocked.

<br clear="all">

**What it won't do:** judging an architecture (use the [Platform Engineering Lead Agent](https://github.com/bhaweshtibrewal/platform-engineering-lead-agent)) or deep security testing (use the [Security Engineer Agent](https://github.com/bhaweshtibrewal/security-engineer-agent)).

<details>
<summary><b>Everything it does, in full</b></summary>

**"Done, all tests pass", says your coding agent. Because one test is gone, one is skipped and one asks for less.** A normal
review looks at what was added. This looks at what was taken away:

```text
$ python3 scripts/what_went_missing.py scripts/sample-change.diff
TESTS. Was the code wrong, or the test?
  src/orders.test.ts:3  this test is gone: "another customer cannot read the order"
  src/orders.test.ts:5  expects less than before: expect(o.total).toBe(4900)  ->  expect(o.total).toBeDefined()
CHECKS. Who does this check now?
  src/orders.ts:7  a check is gone: const user = await requireUser(req)
NUMBERS. Who decided the new number?
  src/orders.ts:10  const discount = Math.min(order.discount, 20)  ->  80
RULES. What was the error that this hides?
  src/orders.ts:9  acts differently in a test: if (process.env.NODE_ENV === "test") return { ok: true }
12 to answer. On purpose is a fine answer, if the change says so.
```

Shortened. A line that only moved is not listed. It reads the diff as text and knows JavaScript, TypeScript, Python, SQL and
common settings. It does not see wrong logic: that is what the review after it is for. Run it inside
`skills/code-reviewer-agent/`.

1. **What went missing.** Tests, checks, limits, errors, rules, data and exports that a change took away. New packages too.
2. **Who else must look.** Paths, routes, words and risky calls that call for a security, data, money or legal check. With no
   signal it says what it looked for and leaves the decision to you.
3. **Findings with proof.** File, line, severity, fix and the request or test that shows it. The check refuses lines that do not
   exist.
4. **One verdict.** Safe to merge, merge with the owner's yes or blocked.
5. **One fix round.** Only the findings, each important case run again.
6. **A brief for a fresh reviewer**, with the code and without the author's reasons.

It never edits the code it reviews.

</details>

<details>
<summary><b>Repeat the runs on this page</b></summary>

Every terminal on this page is a captured run of the files in this repo. Nothing in it was edited, long lines are only
wrapped. To repeat them:

```bash
git clone https://github.com/bhaweshtibrewal/code-reviewer-agent
cd code-reviewer-agent/examples
python3 ../skills/code-reviewer-agent/scripts/what_went_missing.py agent-says-done.diff
python3 ../skills/code-reviewer-agent/scripts/review_tools.py triggers change.diff
python3 ../skills/code-reviewer-agent/scripts/review_tools.py lint findings.txt
python3 ../skills/code-reviewer-agent/scripts/review_tools.py lint findings-fixed.txt
```

</details>

## Quick install

```bash
npx skills add bhaweshtibrewal/code-reviewer-agent
```

Every install route is under [Install](#install).

## Use it over MCP

Load this agent, or the whole AI crew, into any MCP client (Claude Code, Claude Desktop, Cursor, Codex,
Gemini CLI and more) with the free local MCP server [bhaweshtibrewal-crew](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew).
It runs on your own machine and checks every file against the hub catalogue.

```bash
# this agent only
claude mcp add code-reviewer -- npx -y bhaweshtibrewal-crew --only code-reviewer-agent
# the whole crew
claude mcp add crew -- npx -y bhaweshtibrewal-crew
```

Setup lines for other clients are in the [MCP server README](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew#readme).

<details>
<summary><b>First run</b></summary>

## First run

You get a first result from what you paste or point at, before any question. Then the skill reads `.crew/profile.md` (shared
by every crew member) and `.crew/code-reviewer-agent.md` if they exist, asks at most 3 short questions with defaults and offers to
save the answers: the command that runs the tests, the base branch and which parts must always be read before they go in. Skip any question, or say "reconfigure" later. No secrets are
stored, only environment variable names.

</details>

<details>
<summary><b>When to use it and example prompts</b></summary>

## When to use it

The skill loads when a request looks like one of these:

- "Review this branch before I merge."
- "Give this pull request one independent review."
- "Do we need a security review for this diff, or is the normal review enough?"
- "Check this fix round."
- "This already shipped. Give it the background review and tell me if anything must roll back."

## Example prompts

```text
Give this branch one independent review against main and tell me if it is safe to merge.

Which specialist reviews does change.diff need?

Do a PR review of pull request 42 and run the merge check. Does it need a security review?

The builder fixed your findings. Check the fix round only.
```

</details>

<details>
<summary><b>Use it with Claude, ChatGPT, Gemini, Codex, Cursor, GitHub Copilot and local agents</b></summary>

## Use it with

Code Reviewer Agent is one folder in the open Agent Skills format (`skills/code-reviewer-agent/SKILL.md`), so any agent that loads that format can use it as a skill. The routes below follow each tool's own docs. This repo's CI checks the format with the Agent Skills validator.

| Where | How to add it | Docs |
|---|---|---|
| Claude Code | Run `/plugin marketplace add bhaweshtibrewal/ai-agents` then `/plugin install code-reviewer-agent@bhaweshtibrewal` or copy `skills/code-reviewer-agent/` into `~/.claude/skills/` | [Skills](https://code.claude.com/docs/en/skills) |
| Claude apps (web, desktop, mobile) | Zip `skills/code-reviewer-agent/` and upload it as a skill, with code execution on | [Using skills](https://support.claude.com/en/articles/12512180-using-skills-in-claude) |
| Claude API | Upload the folder with the Skills API (`/v1/skills`) | [Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) |
| ChatGPT (Business, Enterprise, Healthcare and Edu) | Skills, then Add, then Upload from your computer | [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) |
| ChatGPT (other plans) | Add `SKILL.md` to a Project (or as a skill where your plan has them) and ask it to follow the file | n/a |
| Gemini app (web, Mac, mobile; 18 or over) | Upload `SKILL.md`, the folder or a `.zip` of it on the Skills page | [Skills for Gemini Apps](https://support.google.com/gemini/answer/17094296) |
| Codex (CLI, IDE extension, app) | Copy the folder into `.agents/skills/` in the repo or `~/.agents/skills/` | [Codex skills](https://learn.chatgpt.com/docs/build-skills) |
| Antigravity and Gemini CLI | Copy the folder into `.agents/skills/` in the workspace or `~/.agents/skills/` | [Antigravity skills](https://antigravity.google/docs/skills), [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) |
| Cursor (now Grok Build) | Copy the folder into `.agents/skills/` or `~/.cursor/skills/` | [Skills](https://docs.grok.com/build/agents-window/skills) |
| GitHub Copilot (VS Code, CLI, cloud agent, JetBrains) | Copy the folder into `.github/skills/`, `.agents/skills/` or `~/.copilot/skills/` | [About agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) |
| Windsurf (now Devin Desktop) | Copy the folder into `.agents/skills/` or `~/.agents/skills/` | [Skills](https://docs.devin.ai/desktop/cascade/skills) |
| OpenCode, goose and other local agents | Copy the folder into `.agents/skills/` or `~/.agents/skills/`; on a local model run `ollama launch opencode` | [OpenCode skills](https://opencode.ai/docs/skills/), [goose skills](https://goose-docs.ai/docs/guides/context-engineering/using-skills), [Ollama](https://docs.ollama.com/integrations) |
| Any other agent | Point it at `AGENTS.md`, or paste `SKILL.md` into its instructions | [AGENTS.md](https://agents.md) |

One copy into the shared `.agents/skills/` folder serves Codex, Antigravity, Gemini CLI, GitHub Copilot, Devin Desktop, OpenCode and goose:

```bash
git clone https://github.com/bhaweshtibrewal/code-reviewer-agent
mkdir -p ~/.agents/skills && cp -R code-reviewer-agent/skills/code-reviewer-agent ~/.agents/skills/
```

Helper scripts run only where the agent can run code. The Gemini app and the Claude API give them no internet access.

</details>

<details>
<summary><b>FAQ</b></summary>

## FAQ

### Is Code Reviewer Agent a Claude skill?

Yes. Code Reviewer Agent is a Claude skill in the open Agent Skills format: Claude Code, the Claude apps and the Claude API all load `SKILL.md` folders. It also installs as a Claude Code plugin from the crew marketplace.

### Does Code Reviewer Agent work with ChatGPT and Gemini?

Yes. ChatGPT Business, Enterprise, Healthcare and Edu workspaces can upload it as a skill. The Gemini app (web, Mac and mobile, signed in, 18 or over) takes a `SKILL.md`, folder or `.zip` upload. On other ChatGPT plans, add `SKILL.md` to a Project (or as a skill where your plan has them) and ask it to follow the file. Every route is under [Use it with](#use-it-with).

### Does Code Reviewer Agent work with Codex, Cursor, GitHub Copilot or Gemini CLI?

Yes. Each of them loads Agent Skills folders, per its own docs. Copy `skills/code-reviewer-agent/` into `.agents/skills/` in your project, or into `~/.agents/skills/` for every project. Cursor is now called Grok Build, and Gemini CLI is being replaced by Antigravity, which reads the same folder. Any other coding agent can follow `AGENTS.md`.

### Can Code Reviewer Agent run with a local model?

Yes, through a local agent that loads skills, such as OpenCode or goose. Copy the folder into `~/.agents/skills/`, then start the agent on a local model, for example with `ollama launch opencode`.

</details>

<details>
<summary><b>Every install route</b></summary>

## Install

### 1. From the crew marketplace (all agents)

```text
/plugin marketplace add bhaweshtibrewal/ai-agents
/plugin install code-reviewer-agent@bhaweshtibrewal
```

### 2. From this repo alone

```text
/plugin marketplace add bhaweshtibrewal/code-reviewer-agent
/plugin install code-reviewer-agent@code-reviewer-agent
```

### 3. `npx skills add`

```bash
npx skills add bhaweshtibrewal/code-reviewer-agent
```

### 4. Manual copy

```bash
git clone https://github.com/bhaweshtibrewal/code-reviewer-agent
cp -R code-reviewer-agent/skills/code-reviewer-agent ~/.claude/skills/
```

For one project only, copy into `<project>/.claude/skills/` instead.

### 5. Codex, Gemini CLI, Cursor, Copilot and other agents

Copy `skills/code-reviewer-agent/` into `.agents/skills/` (one project) or `~/.agents/skills/` (all projects). The route for each
tool is under [Use it with](#use-it-with). An agent that does not load skills can follow `AGENTS.md`.

Installer commands change between versions. If one fails, check it against your tool's docs.

</details>

<details>
<summary><b>Repo layout and checks</b></summary>

## Repo layout

```text
skills/code-reviewer-agent/SKILL.md          the workflow (Agent Skills format)
skills/code-reviewer-agent/references/       tables, templates and the worked example
skills/code-reviewer-agent/scripts/          the scripts the skill runs
tests/                            plain-assert tests (python3 tests/run_all.py)
AGENTS.md                         the same workflow for other agents
tools/check_repo.py               lint: leaks, ids, contact details, house style
.claude-plugin/plugin.json        plugin manifest
.claude-plugin/marketplace.json   single-plugin marketplace
.github/workflows/check.yml       CI: lint, skill format check, gitleaks
CHANGELOG.md                      release notes
```

## Checking the repo

```bash
export CHECK_BANNED_WORDS=path/to/banned-words.txt   # your own private list, one word per line, never committed
python3 tools/check_repo.py --generic   # --generic: the video-study checks (post ids, view counts, captions) are off
gitleaks detect --source .
python3 tests/run_all.py   # the tests: standard library only, no network
pip install skills-ref && agentskills validate skills/code-reviewer-agent   # the skills-ref package installs agentskills
```

In CI the word list comes from the `CHECK_BANNED_WORDS` repo secret (the words themselves, one per line) and the
allow list from the `CHECK_ALLOW_PATTERNS` repo secret (one pattern per line).

</details>

## Make this agent better

Did it get something wrong? You can help from your browser. No terminal and no setup.

- **Tell us what went wrong:** [open the form](https://github.com/bhaweshtibrewal/code-reviewer-agent/issues/new?template=agent-got-it-wrong.yml&agent=Code%20Reviewer%20Agent). It asks three things: what you asked, what came back and what you expected.
- **Fix the words yourself:** [open this agent's text](https://github.com/bhaweshtibrewal/code-reviewer-agent/edit/main/skills/code-reviewer-agent/SKILL.md), change it and press the green button. GitHub makes
  your own copy and the pull request.
- **Suggest an agent we do not have:** [open the form](https://github.com/bhaweshtibrewal/ai-agents/issues/new?template=request-an-agent.yml).

Every report gets an answer or a fix within 15 days. [How it works, in one page](https://github.com/bhaweshtibrewal/ai-agents/blob/main/CONTRIBUTING.md).

## About the maker

Built by **Bhawesh Tibrewal**, an AI entrepreneur helping the world adapt to AI. His ventures:

- **[Xtarvrse](https://xtarvrse.com)**: starts and runs AI companies, one for each problem people face with AI.
- **[Quayutec](https://quayutec.com)**: one room where AI agents, tools and people work together.
- **[Xtarwall](https://xtarwall.com)**: agentic security for everything you ship.

Want help getting more from this skill, or a version tuned to your team? Connect with Bhawesh on
[LinkedIn](https://www.linkedin.com/in/bhaweshtibrewal), [GitHub](https://github.com/bhaweshtibrewal) or
[bhaweshtibrewal.com](https://bhaweshtibrewal.com).

## Licence

Apache License 2.0. See `LICENSE` and `NOTICE`.

Code Reviewer Agent, Copyright 2026 Bhawesh Tibrewal.

> **See every agent in Bhawesh Tibrewal's AI Crew:** [the crew hub](https://github.com/bhaweshtibrewal/ai-agents) · [the website with every agent](https://bhaweshtibrewal.com/ai-agents/)
