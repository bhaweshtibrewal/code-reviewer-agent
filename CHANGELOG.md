# Changelog

All notable changes to Code Reviewer Agent are listed here. Versions follow semantic versioning.

## v0.5.1

- Fixed: `what_went_missing.py` said nothing when a timeout, a limit such as `take: 50` or a cookie setting such as `httpOnly` was deleted from a call that stayed. Each one has its own line now: `option gone: timeout=10`. It is quiet when the option moved inside the same change or went with the whole call. **A change that passed before can give exit code 1 now.**

## v0.5.0

- New: `scripts/what_went_missing.py` lists what a change quietly took away: tests that are gone, skipped or expect less, checks and limits removed, errors swallowed, rules switched off, code that acts differently in a test, data dropped, exports that disappeared and new packages. It reads a diff only. Tests included.
- New: `lint --proof` refuses a Critical or a Major without the request, input or test that shows it. Without the flag nothing changes. `references/findings-format.md` says what counts as proof for six kinds of bugs.
- Changed: a founder who works with a coding agent is the default. `SKILL.md` is shorter and gives a first result before it asks anything.

## v0.4.1

- `review_tools.py triggers` no longer misses risky diffs. It reads `apiKey`, `api_key` and `stripe.paymentIntents` as words, reads routes inside strings such as `/admin/users` and knows payment providers.
- It now finds risky calls: raw HTML, shell and eval calls, SQL built from strings, a fetch of or a redirect to a caller's address, unsafe deserialising and safety checks switched off.
- When it finds nothing it says what it looked for and that a person still decides. It used to say that one normal review is enough.
- Everyday code such as `maxTokens` or a link to `/login` stays without a trigger. A test compares the reference table with the code.

## v0.4.0

- Anything a user can feel gets one independent look before release. Only internal work with no effect on users may ship first.
- A fix for a Critical or a Major finding is checked again by someone other than the fixer.
- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- `examples/`: the input files of the runs in the README, so you can repeat them.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `code-reviewer-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
