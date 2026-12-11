# Claude account options (A / B / C)

**Current choice: C.** Decided 2026-12-05. Switching is planned for in advance; see the steps below.
Linked from [`PLAN.md`](PLAN.md) §8 · Status in [`curr.md`](curr.md)

**What these options cover:** only the two Claude jobs, **fact-checking** and **script writing**.
These stay the same in every option:
- News scanning and research run on the owner's personal **Gemini** (Antigravity CLI in script mode, or the free Gemini API as a fallback). ₹0.
- Voice costs about ₹100 a month. Everything else is ₹0.

---

## At a glance

| | **A: Personal API key** | **B: Personal Claude Pro** | **C: Employer's Claude Enterprise** ✅ current |
|---|---|---|---|
| How you pay | Per use | Fixed monthly plan | ₹0 to owner |
| Claude cost / month | ~₹700–1,300 | ₹1,999 (app store) – ₹2,399 (web) | ₹0 |
| **Total / month** | **~₹800–1,400** | **~₹2,100–2,500** (over budget) | **~₹100** |
| Runs automatically every day | ✅ Yes | ❌ No: the owner starts each run | ✅ Yes |
| Content ownership | 100% owner | 100% owner | Made with company resources (see note) |
| Depends on the current job | No | No | Yes |
| Pipeline backend | `anthropic_api` | `claude_code` | `claude_code` |

*Costs are estimates for 30 Shorts and 8 long videos a month. Phase 1 replaces them with measured numbers.*

---

## How the pipeline stays switchable

1. **All Claude calls go through one module**, `pipeline/common/llm/claude.py`, which has two backends:
   - `claude_code`: runs Claude Code in script mode (`claude -p …`) on this Mac, using whichever account Claude Code is logged into. Used by **C** and **B**.
   - `anthropic_api`: the Anthropic Python SDK with personal credentials. Used by **A**.
2. **Prompts live in `prompts/`** as plain files. Every backend uses the same prompts.
3. **Outputs are checked against the same JSON schemas**, so later stages never know or care which backend ran.
4. **Every call logs its token use, and what it would cost on the API**, into the run's `status.json`. So we always know what switching to A would cost.
5. **Settings live in `.env`.** Switching means changing a line or two:

```
CLAUDE_BACKEND=claude_code     # claude_code (B, C) | anthropic_api (A)
CLAUDE_MODEL=claude-opus-5-5
SCHEDULER_ENABLED=true         # must be false for option B
ANTHROPIC_API_KEY=             # option A only (or use `ant auth login` instead)
```

6. **Self-test:** `.venv/bin/python -m pipeline.selftest claude` runs one tiny live fact-check (web search plus source quote) on the active backend. Run it after every switch.
   *2026-12-05: passed on `claude_code` (option C). It cost ₹0 billed, about ₹2.5 at option-A prices.*

---

## Option C: employer's Claude Enterprise (current)

- **Setup:** none. Claude Code is already installed and logged in on this Mac. No API key needed.
- **Runs:** fully automatic through the launchd schedule. Anthropic's business terms allow automated use.
- **Owner's notes (2026-12-05):**
  - Admins won't see this usage.
  - The employer's OK was not sought.
  - The pipeline must stay easy to move to A or B.
- **Known risk, kept on record:** the channel's scripts and fact-checks are made with company resources. Revisit this before monetisation or the first sponsorship (see "When to switch").

## Switch to A: personal Anthropic API

1. Create a **personal** Anthropic Console account (separate from the work account), add credits, and set a **monthly spend limit** (e.g. about ₹1,300).
2. Credentials. Pick one:
   - `ant auth login` (browser sign-in, no key to handle), or
   - create an API key and put it in `.env` as `ANTHROPIC_API_KEY`.

   ⚠️ If you use `ant auth login` on this Mac and Claude Code ever says its own login is expiring or has ended, run `/login` in Claude Code first. Otherwise Claude Code can quietly switch to the personal sign-in and bill your work conversations to it.
3. In `.env`, set `CLAUDE_BACKEND=anthropic_api`.
4. Run `python -m pipeline.selftest claude`.
5. Done. The schedule stays as it is.

## Switch to B: personal Claude Pro

1. Subscribe to Claude Pro on a **personal** account.
2. Give the pipeline its own Claude Code login, so your work login isn't touched. We'll set up a separate Claude Code profile for the pipeline and confirm the exact method when switching.
3. Keep `CLAUDE_BACKEND=claude_code` and set `SCHEDULER_ENABLED=false`. Personal plans don't allow unattended scripted use.
4. Start runs yourself:
   - `python -m pipeline.lanes.shorts` each morning
   - `python -m pipeline.lanes.long` twice a week
5. Run `python -m pipeline.selftest claude`.

---

## When to switch (suggested; the owner decides)

| Trigger | Move to |
|---|---|
| Changing jobs, losing access, or hitting usage limits | **A** |
| Before YouTube monetisation starts or before the first sponsorship, so all paid content is clearly made on your own accounts | **A** |
| You want Claude Pro for personal use anyway and don't mind starting runs by hand | **B** |

## Change log
- **2026-12-05:** Options drafted. **C chosen.**
