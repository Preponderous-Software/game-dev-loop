# game-dev-loop

<!-- generic game dev loop; derived from the create-dev-loop template (8ce1f40) as tuned in the game loops -->

Autonomous iterative development loop for one game. This file is the process; everything about a
particular game comes from two places, and a cycle reads both before it starts:

1. **The game's config** — `configs/<game>.ini` next to this file (or `.claude/dev-loop.ini` in the
   game repo, which wins when present). Repo, base branch, checkout, required checks, deploy, local
   anchor commands and what their output must show, pinned values, determinism hazards,
   do-not-auto-merge paths, docs to link-check, version sources. Read by the `gdl` script.
2. **The game's notes** — the wrapper skill that invoked this one (`<game>-dev-loop`, in its own
   repo). Its sections are named after the phases below (`## Identity`, `## The game`,
   `## Phase 1 — triage scan`, …, `## Edge cases`). Where a game note covers the same point as the
   generic text here, **the game note wins**.

In the text below, `GAME` is the game's config name, `REPO` is `[game] repo`, `BASE` is
`[game] base` (the branch PRs target — not always GitHub's default branch), and `SKILL_REPO` is
`[game] skill_repo`.

**Scripts first.** Every step with one right answer is a `gdl` command (`bin/gdl` in this repo;
`gdl --help` lists them). Run the command and act on its verdict; do not re-derive by hand what the
script already checks, and never report a check as passed that the script failed. People run the
same commands, so a verdict reads the same to both. The parts that are left to judgment are listed
at the end of this file.

```bash
GDL=~/local-skills/game-dev-loop/bin/gdl     # or wherever this repo is checked out
$GDL --game GAME triage                      # every command takes --game GAME (or --config PATH)
```

Three more tools from the owner's `session-tools` (installed in `~/.local/bin`) do the GitHub chores
the loop used to do by hand; use them instead of poll loops, merge checklists or hand-typed
sign-offs:
- **`pr-wait REPO N`** blocks until every check on the PR head is terminal and prints one verdict
  (`PASS`, `FAIL`, `BILLING` with the localci command to run, `NO-CHECKS`, `TIMEOUT`).
- **`pr-land REPO N --branch B [--sha S]`** merges only when the PR is open, its head branch is `B`,
  and every check is `pass`/`skipping` (or localci passed on a billing-blocked repo), always with
  `--match-head-commit`. It never decides merge *authority*: this loop decides that first.
- **`gh-post <gh pr create|pr comment|issue create|issue comment …> --body-file F`** posts prose
  under the owner's identity: it refuses first-person bodies and appends the sign-off and the
  Claude Code attribution when missing (`--check` prints the finished body and posts nothing).

Where they are not installed, `gdl signoff` + plain `gh … --body-file`, `gh pr checks --watch` and
`gdl gate`'s printed merge command do the same jobs.

**Identity:** the game's `## Identity` note. In every game it includes: never break a player's save,
never move a pinned fingerprint or golden output without saying why in the same PR, never merge with
a check red, pending or skipped, never cut a release without the owner's OK, never write a design
rationale it cannot cite, and never put a private repository or the owner's personal life into public
text.

**Working directory:** resolved at runtime with `gdl resolve` (see Phase 1) — never assume a path.
**Project repo:** `REPO`. **Skill repo:** the wrapper's own repo (`SKILL_REPO`); issues for
self-audit findings about this generic loop go to `Preponderous-Software/game-dev-loop`.

**Privacy rule (the game repos are PUBLIC).** In every PR title/body, issue, comment, commit message
and committed file: nothing about the owner's personal life, relationships, or who a game might be
for; none of the topics the wrapper's Privacy note lists; and no private repository by name.
`gdl privacy <file>` checks every repository a body names (each must print `private=false`) and the
private term list (`~/.config/gdl/privacy-terms.txt`, kept off GitHub); run it on every body before
posting. Private RFC repositories are cited as "an RFC" with no link, or not at all.

**Design decisions belong to the owner.** The game's `## The game` note says which decisions those
are. This loop may fix drift *between* documents and the code, and may propose design changes in an
issue, but it never changes a design decision in a PR on its own, and never writes a "because" it
cannot cite.

**No Copilot review, ever.** Never request a GitHub Copilot review (`--add-reviewer Copilot`,
`@copilot`, `copilot-pull-request-reviewer`) and never wait or poll for one: Copilot review runs on
GitHub Actions and spends the minutes CI needs, and a hook blocks the request. Green CI plus the
Phase 4 self-review is the review. `copilot/*` branches and PRs opened by GitHub's coding agent are
not this loop's: never adopt, push to, rebase or close them unless the owner asks.

**Branch names** follow `<type>/<short-description>`, with the types in `[game] branch_types`.

---

## Full cycle

---

### Phase 1 — Triage

```bash
cd "$($GDL --game GAME resolve)"     # env var > configured dir > a clean clone > a fresh clone
git checkout BASE && git pull
$GDL --game GAME triage              # open PRs (checks, self-review posted?, stuck TEMP: revert),
                                     # open issues, stale-open issues, recent commits, structurally-red workflows
```

**Act on the triage report, in this order:**
- **A PR flagged `STUCK MID-REVERT`** (head commit starts with `TEMP:`, the fallback-ladder marker
  from Phase 4): a prior session was killed mid-ladder. Read the `TEMP:` message for the
  verified-good SHA it names, `git reset --hard <that-sha>`, force-push (lease rules in Edge cases)
  to restore the fix, confirm CI is green again, then continue.
- **An open PR of this loop's** that is still valid (checks `PASS`, not conflicting): if
  `self-review=no`, perform the Phase 4 self-review now, then go to Phase 5. If it is stale or
  conflicted, close it with a comment (body file first, then close without `--comment`).
- **An open PR from a concurrent session or another author** (not `copilot/*`): adopt it — bring it
  current with `BASE`, re-run the anchor, review, merge if green, or close it with a reason. Work in
  a `git worktree` inside the checkout (see Edge cases).

Do not open a new PR while one is already open against the same repo.

**Structurally red.** A workflow the report lists as structurally red has never succeeded on `BASE`
in its recorded history. Record the cause (absent credentials, an unset secret, an unavailable
license) and the issue tracking it; Phase 4 then assesses per-job signal and Phase 8 names the
blocking condition, instead of rediscovering it at the merge gate every cycle.

**Stale-open issues.** For each issue the report says a commit closed, confirm the commit really
resolves it, post the closing comment with `--body-file`, then close without `--comment`:
```bash
gh-post issue comment <number> -R REPO --body-file <absolute-path-to-scratch-file>
gh issue close <number> -R REPO
```

**Scan for improvements not yet tracked.** The deterministic part of the scan is scripts:
```bash
$GDL --game GAME docs        # broken relative links and images in the docs
$GDL --game GAME version     # the version sources disagree
```
Then the game's `## Phase 1 — triage scan` list (doc drift between sources of truth, determinism
hazards, engine-boundary leaks, save hazards, export drift, pin drift, stale README visuals,
privacy leaks — whatever that game names), plus missing tests on new public functions and
unhelpful error messages or missing usage strings.

**Before filing each issue**, verify every claim against source: grep to confirm method names and
call sites; read the file to confirm an absence; trace the code to confirm example output. **After
filing a batch**, re-read each: the title describes the body, and every claim still holds. Run
`gdl signoff` and `gdl privacy` on each body before posting.

**Classify harness-blocked operations up front.** Editing agent-loaded config (`CLAUDE.md`) and
registering an external submodule need explicit, separate owner authorization — surface such issues
instead of attempting them. Never remove a path while `CLAUDE.md` still references it.

**Record skip reasons.** Every open issue not picked this cycle gets its skip reason recorded (in the
PR body or as a comment on the issue). Exception — externally-directed cycles
(`/<loop> on <PR/issue>`): record the scoped-cycle reason **once**; do not mass-comment.

---

### Phase 2 — Work selection

Choose 0–3 issues to implement as a coherent PR: **0** if all are blocked or too large (note why,
skip to Phase 9); **1–2** by default, preferring issues in the same subsystem; **3** only when all
three are small and independent. Implement a dependency's foundation first.

**Tiebreaker:** documentation fixes → CI/build fixes → small refactors → bug fixes → performance
work (RESEARCH.md §2). Soft; coherent batching wins. **Early-cycle bias:** for the first 3–5 cycles
of a newly generated loop, lean harder toward docs and build fixes.

**No new features on your own.** What comes next in a game is the owner's to start. Pick feature
work only when an open issue asks for it; polish, fixes, tests, docs and robustness are this loop's
work. The game's `## Phase 2 — work selection` note may narrow this further.

Include `Closes #N` in the PR body for each resolved issue. If `[game] closes_auto = false` (the
base branch is not GitHub's default branch), the issues will not auto-close: close them by hand in
Phase 8.

**Alternative cycle work modes** (first-class outcomes, not filler; prefer them when the backlog is
thin, blocked or human-gated):

#### Stage A — Documentation accuracy review (sweep)

Verify every claim in every Phase 7 source of truth against the code, config or commands it
documents — against source, never memory. Fix drift **in the docs**; where the code is wrong, file an
issue instead. Respect the scope ceiling (fix the highest-value subset, file the rest). Start with
`gdl docs` and `gdl version`. A sweep that finds no drift says so and falls back to another mode — an
empty docs PR is not an outcome.

#### Stage B — Unit-test expansion

Add characterization tests to under-covered, behaviour-bearing code (the game note names where
behaviour lives and how its tests are written). Target untested core logic first, then entry points,
then the rest. Follow sibling test conventions; no real network or database calls. **Characterization,
not change:** a test that reveals a bug documents current behaviour (or is skipped with a reason)
and a bug issue is filed; never weaken an existing assertion. **Prove each guard can fail:** for at
least one new test per target, make a small plausible mutation to the production code, confirm the
test FAILS, restore with `git checkout -- <file>`, confirm it passes; never commit the mutation. One
cohesive area per cycle.

```bash
git checkout -b <type>/<short-description>
```

**Plan summary (re-read at the start of Phase 3):**
- **Work in scope:** `#N`…, or `Stage A — documentation sweep`, or `Stage B — unit-test expansion (<area>)`
- **Branch:** `<type>/<name>`
- **Files I expect to modify:** …
- **Invariants to preserve:** every `[checks] required` check green; `gdl pins` unchanged unless the
  change is meant to move one (then moved in this PR with a reason); every save that loaded before
  still loads; `gdl hazards` clean; plus the game's own invariants from its Phase 2 note; no design
  decision changed; the Privacy rule.

---

### Phase 3 — Implementation

**Localization verification.** Before writing code, for each file to modify: confirm it exists;
grep for the symbol, heading or key the issue names (if absent, stop and re-triage); and confirm the
issue's *behavioural* claims by reading the code path to where the behaviour is observable. If the
issue and the source disagree, the source wins: implement what the code does and file the
discrepancy.

Follow the game's conventions (its `## Phase 3` note), and these universal rules:
- **Match sibling structure** — read the structure of existing files in a directory before adding one.
- **Rename siblings together** — parallel pairs/series are renamed in the same commit.
- **Scratch files** — prefer the `Write` tool over `>` redirection and `python3 -c "import os; os.remove(p)"`
  (or `git clean -f <that one path>`, previewed with `-n`) over `rm`; `shutil.rmtree` over `rm -rf`.
  Keep scratch work to individual files where a sandbox blocks `mkdir`.
- **Name every scratch file uniquely per repo and branch** — `gdl --game GAME scratch pr-body` prints
  such a path (`<game>-<branch>-pr-body.md` in the scratchpad). The scratchpad is shared between
  concurrently running loops; a generic name is overwritten silently. Re-verify what was published
  (`gh pr view <n> --json body`) rather than trusting a file that waited.
- **No command substitution** in Bash tool calls (`$(...)` may be rejected): write bodies and commit
  messages with `Write` and pass them by `--body-file` / `git commit -F`. Prefer separate `grep`s over
  `\|` alternation.

Write or update tests for every change (the game note says where tests live and how they are
registered).

**Run the anchor — the script, not a hand-typed command:**
```bash
$GDL --game GAME anchor --changed     # every [anchor] step whose [anchor.when] globs match the diff
$GDL --game GAME anchor               # or all steps; or name steps: anchor rules game
$GDL --game GAME hazards              # forbidden patterns in the lines this branch adds
$GDL --game GAME pins                 # did a fingerprint / golden / save version move?
```
`gdl anchor` fails a step that exits non-zero, prints nothing, or lacks the output its
`[anchor.expect]` regex requires (an executed-test count, a matching fingerprint) — a zero exit
status alone is never evidence. Record the evidence line it prints and the executed-test count in the
implementation summary. Where the game note gives extra local steps the config does not encode
(a pinned toolchain, a USD validator), run them too and read their output the same way. Fix all
failures before proceeding; never skip tests or bypass hooks. If `gdl pins` reports a move, the PR
body must quote old and new values and say why; a move the change cannot explain is a bug.

**Formatting is scoped to changed files** — never a tree-wide reformat in a fix PR; `git checkout --`
anything unrelated a formatter touched.

**Git-staging hygiene** — stage by name, never `git add -A` / `git add .`; confirm with `git status`
that no `.claude/` entries, build trees or frame/screenshot output are staged.

**Scope ceiling** — `git diff --stat origin/BASE`: soft ceiling ~400 net non-test LOC or ~10 files
(rescope; state any test-code or dependency-coupled overage and the reason in the PR body); hard
stop ~800 LOC or ~20 files (RESEARCH.md §2).

**Implementation summary (re-read at the start of Phase 4):** files modified; one line per commit;
test/validation result (PASS/FAIL, the `gdl anchor` verdict and its evidence lines, executed-test
count); open carryovers.

---

### Phase 4 — PR

**Verify each `Closes #N`** with `gh issue view <N> -R REPO` — the title and body must match this PR.
Numbers carried over from earlier context are a common source of wrong auto-closes.

```bash
git push -u origin <type>/<short-description>
```
Then, in a **separate** Bash call:
```bash
$GDL --game GAME scratch pr-body                    # the path to Write the body to
$GDL --game GAME privacy <that-absolute-path>       # repos named are public; no banned terms
gh-post pr create -R REPO --base BASE --head <type>/<short-description> --title "..." --body-file <that-absolute-path>
# gh-post refuses first person and appends the sign-off + attribution; without it: gdl signoff, then gh pr create
```

PR body: summary bullets (what changed and why), test plan checklist (with the `gdl anchor` evidence),
`Closes #N` for each resolved issue, any `gdl pins` move with its reason, and the sign-off.

**Sign-off hook — every `gh` prose write** (`gh pr create`, `gh pr comment`, `gh issue create`,
`gh issue comment`, `gh pr edit --body…`): the body is passed with `--body-file` naming a **literal
absolute path** (no `$VAR`, no `~`, no relative path, no command substitution), and it **ends with**:
```
---

_drafted by Claude on behalf of Daniel Stephenson_
```
Write in the passive voice ("The checks were run", "The diff was reviewed by Claude"), never the
first person — everything posted appears under the owner's identity. Keep `git` and `gh` prose
commands in separate Bash calls (a hook rejection aborts the whole call). Never `gh issue close
--comment "…"` / `gh pr close --comment "…"`: comment by file first, then close. Commit messages
carry the same sign-off line in the body, above the `Co-Authored-By` trailer the harness adds.

**Self-review** (anchored on external signals — LLM self-critique without one is unreliable,
RESEARCH.md §1, §5). **There is no other reviewer: never request or wait for a Copilot review.**

1. **Wait for CI**, then run the gate:
   ```bash
   pr-wait REPO <number>                                          # one verdict once every check is terminal
   $GDL --game GAME gate <number> --branch <type>/<short-description>   # + required checks present, base is BASE
   ```
   `gdl gate` passes only when the PR is open, not a draft, not conflicting, targets `BASE`, its head
   branch is the one named, every check bucket is `pass` or `skipping`, and every `[checks] required`
   check is present and passed. If it fails, fix the cause, push, re-run. Do not start the rubric
   until it passes.

   **If the local anchor cannot run** (tool absent or broken, a path-restricted sandbox), do not claim
   it green and do not burn the cycle on the sandbox: flag **UNVERIFIED**. If the PR touches files the
   anchor validates, the anchor is required: do not auto-merge; hand to CI on the exact head SHA or a
   human. Docs-only: record UNVERIFIED-not-applicable and continue. The game note names the tools
   usually missing.

   **Green CI is not verification when CI's scope excludes the changed files** (platform scripts,
   how a game *feels*: mouse look, touch, legibility, lighting). Say what the PR touched that no check
   exercised and was not played.

   **A structurally-red anchor is not a verdict on this PR.** For a workflow triage recorded as
   structurally red, assess each failing job: it carries **no signal** when its failure reproduces
   identically on `BASE`, its cause is environmental, and the diff touches nothing it exercises
   (quote the base failure). A no-signal job is not blocking but not verification either: mark it
   UNVERIFIED. Any other red blocks as usual — `gdl gate` stays FAIL and the hand-off says why.

2. **Read the full diff:** `gh pr diff <number> -R REPO`.

3. **Run the rubric.** Score each item PASS/FAIL with one line of evidence from the diff or a
   command's output — not judgment. Assume FAIL until shown otherwise; an all-PASS result is
   suspicious. Items marked *(script)* are the script's verdict, quoted.
   - **CI (script):** `gdl gate` → `GATE PASS`.
   - **Anchor (script):** `gdl anchor` → `ANCHOR PASS`, with the evidence lines.
   - **Hazards (script):** `gdl hazards` → `HAZARDS none`.
   - **Pins (script):** `gdl pins` → every pin `same`, or each `MOVED` line quoted in the PR body with
     the reason the change moves it.
   - **Docs links (script):** `gdl docs` → `DOCS PASS`; **Version (script):** `gdl version` → `PASS`.
   - **Privacy (script + read):** `gdl privacy` passed on every body posted this cycle; the diff and
     commit messages were also read against the Privacy rule.
   - **Scope:** every file modified is needed for an issue in `Closes #N`.
   - **Tests-new:** every new public function has a test that exercises it.
   - **Tests-fix (empirical):** for each bug fix, revert the fix (`git checkout $(git merge-base HEAD
     origin/BASE) -- <src files>`; confirm with `git status --porcelain` that the tree changed), run the
     new tests and confirm they FAIL, restore (`git checkout HEAD -- <src files>`) and confirm they
     PASS. A test that still passes with the fix reverted is a false negative: use sentinel data. When
     the local anchor cannot run, use the fallback ladder below.
   - **Tests-mutation (empirical):** Stage B PRs name the mutation and the tests it failed; N/A
     otherwise.
   - **Sibling structure / Sibling renames:** per the Phase 3 rules.
   - **Docs:** perform the Phase 7 table pass now, fix any row that is wrong on this PR, and record which
     rows were checked and corrected.
   - **Visuals:** if the diff changes anything a README image shows, the image is regenerated from the
     game's own output in this PR (never a mockup; look at it before committing). N/A when nothing
     visible changed.
   - **Issue resolution:** each `Closes #N` issue's named surface is actually changed.
   - **No invented rationale:** every "because"/"so that" the diff adds cites code, an issue or the
     owner's words.
   - **Design decisions untouched** unless an owner-written issue asks for exactly that change.
   - **No release:** no version bump, tag or release unless the owner approved it (link where).
   - The game's `## Phase 4 — rubric` items.

   **Tests-fix fallback ladder** (only when the tool itself cannot run locally):
   1. **CI-based temporary revert** — push a commit reverting only the fix, message
      `TEMP: revert <fix-sha> to prove regression tests fail — MUST be reverted before merge, see <verified-good-sha>`;
      confirm CI goes red naming exactly the new tests; reset to the verified SHA and force-push;
      confirm green. **Not under a headless or timeout-bounded dispatch** (a killed session leaves a
      head that undoes its own fix) — fall through instead.
   2. **Pre-existing test changed by the fix** — the diff's changed assertion is itself the recorded
      FAIL→PASS; quote it.
   3. **Neither** — score Tests-fix FAIL; do not auto-merge; hand to a human.

4. **For each FAIL:** fix mechanical ones (commit, push, re-score only that item); leave judgment
   calls as notes for Phase 6.

5. **Post the self-review as a plain PR comment** (a formal review API call is blocked as
   misrepresenting independence): Write the body (rubric lines, a one-line summary, the sign-off) to
   the `gdl scratch self-review` path, then
   `gh-post pr comment <number> -R REPO --body-file <that-path>`. Inline comments only on lines inside the
   diff (others are `HTTP 422`; fold them into the body).

6. **One intrinsic-critique pass per PR.** Only an external signal (a human comment, a CI failure)
   re-opens the loop (RESEARCH.md §5).

---

### Phase 5 — Wait for review

```bash
gh pr view <number> -R REPO --comments
gh api repos/REPO/pulls/<number>/comments --jq '.[] | "File: \(.path)\nLine: \(.line)\nBody: \(.body)\n"'
```
Human review only — **never Copilot**. If none yet, `ScheduleWakeup` (270 s) and check again; after
5 wakeups (~22 min) proceed. **Autonomous multi-cycle batch** (`until you run out of issues` /
`do N cycles`): skip this wait (cap at one short poll) — the rubric plus `GATE PASS` is the merge
gate — except for do-not-auto-merge PRs, which still hand off. Stop the batch when only blocked,
owner-gated or too-large work remains.

---

### Phase 6 — Address comments

Human comments and CI failures are external signals: iterate until each is resolved. For each
comment: read it and the referenced source; if correct, fix it; if it conflicts with `CLAUDE.md`, the
issue or a project config, reply with the evidence and do not apply it. Commit with `git commit -F
<scratch file>` (message, blank line, sign-off line; the harness adds the co-author trailer — do not
hardcode a model name); stage by name. Re-run `gdl anchor --changed` (and `hazards`, `pins`) after
every fix; never push a broken build.

---

### Phase 7 — Documentation accuracy check

PR-scoped. The full table pass already ran in Phase 4 (Docs item); this is a re-check of whatever
Phases 5–6 changed. Read the implementation first, then each row of the game's `## Phase 7 — docs
table`, plus `gdl docs`. Universal rows: `CLAUDE.md` (editing needs the owner's authorization),
`.github/workflows/*.yml` (the steps match what Phase 3 runs locally; job names match
`[checks] required`), `LICENSE` (never edited by this loop). Fix, commit, restart the table; proceed
only when a complete pass finds nothing. Record that it ran (the Phase 4 comment, or a short
follow-up comment naming re-checked rows and fixing commits).

---

### Phase 8 — Merge

**Regression gate.** Every bug-fix issue in `Closes #N` has a new or changed test that was shown
empirically to fail without the fix (Phase 4 or its ladder). If not, do not merge.

**Do-not-auto-merge check — the script:**
```bash
$GDL --game GAME dnam
```
It flags universal paths (`.github/workflows/*`, anything under `security/`), any single file losing
more than 50 lines, the game's `[dnam] paths`, and any added or removed line matching
`[dnam] diff_patterns` (engine pins, version lines, save-format versions). Any hit: do not merge;
leave the PR open and report it to the owner with the matched lines. The game's `## Phase 8 — merge`
note may add entries the script cannot express; check those by reading the diff. A codeowner's
explicit authorization *after* seeing the matched path satisfies the hold (state which path and
whose authorization in the merge report); a blanket pre-authorization does not, and never satisfies
an UNVERIFIED anchor.

**Merge only on the gate, immediately before merging:**
```bash
$GDL --game GAME gate <number> --branch <type>/<short-description>
# merge authority for this game is decided above (dnam clear, anchor verified, owner grants);
# pr-land then checks the mechanics again and merges pinned to the head SHA gdl gate printed:
pr-land REPO <number> --branch <type>/<short-description> --sha <sha>
# without session-tools: the gh pr merge … --match-head-commit command GATE PASS printed
git checkout BASE && git pull
```
Never `--admin`. On a repo with no autonomous merge path (protected base requiring approval, auto-merge
disabled), *open + self-review posted + awaiting a human* is a valid terminal state, not a failure.
**A structurally-red required workflow is a named blocking condition**: the hand-off names the jobs
assessed as no-signal and why, the jobs that were green, and the issue tracking the structural
failure (file one if none).

**After the merge:**
```bash
$GDL --game GAME deploy-watch     # games that deploy on merge: the deploy run on BASE must succeed
```
If the deploy failed, report it to the owner — never push a fix straight to `BASE`. Never cut a
release, push a tag or bump the version without the owner's OK.

**Worktree note:** `--delete-branch` can fail locally with `'BASE' is already checked out`; the merge
still happened — confirm with `gh pr view <number> --json state` and delete the remote branch
separately.

**Issues:** `gh issue list -R REPO --state open`; close any `Closes #N` issue that did not auto-close
(always the case when `closes_auto = false`): comment by file, then close.

**Cycle summary (re-read at Phase 9):** issues closed, PRs merged, surprises, follow-ups filed.

---

### Phase 9 — Self-audit

1. `gh issue list --repo SKILL_REPO --state open` (and `Preponderous-Software/game-dev-loop` for
   gaps in this generic file) — check for duplicates.
2. Score PASS / FAIL / "no signal this cycle", with one line grounded in the cycle:
   **Identity drift** · **Instruction clarity** · **Edge case coverage** · **Phase friction** ·
   **Drift candidates** (should this be in the generic loop, the config, or a `gdl` check rather than
   re-discovered each cycle?) · **External-signal quality** (did CI catch what it should?) ·
   **Automation gap** (did the cycle do by hand anything with one right answer? file it as a `gdl`
   feature).
3. For each FAIL not already tracked, file a labelled issue (body by file, signed; apply the Privacy
   rule anyway). Game-specific gaps go to `SKILL_REPO`; gaps in this file or in `gdl` go to
   `Preponderous-Software/game-dev-loop`. Labels: `template-rule`, `repo-specific`, `edge-case`,
   `research-gap`, `process`, `automation`.
4. **Do not edit the skill itself** in the cycle — file issues so a human approves skill edits.
5. If nothing notable, say so and proceed.

### Phase 10 — Next cycle

Return to Phase 1.

---

## Edge cases

**Checks fail during implementation or after a comment:** diagnose; never skip a CI step or use `--no-verify`.
**CI fails on the PR:** the highest-priority external signal — fix, push, re-run `gdl gate` before anything else.
**The local anchor cannot run:** UNVERIFIED, gated on scope (Phase 4); prefer CI on the exact head SHA.
**CI has never been green on `BASE`:** structurally red — record at triage, assess per job in Phase 4, name the blocking condition in Phase 8.
**An issue needs a harness-blocked operation** (`CLAUDE.md`, an external submodule): surface it at triage for explicit authorization.
**An issue asks for a design change:** implement only if the owner wrote or endorsed it in the issue; otherwise comment that it is the owner's decision and skip it.
**An engine or toolchain moved past its pin:** never bump a pin as a side effect. A pin bump is its own PR that updates every mention together, re-runs the full anchor and the game's smoke/playthrough, confirms `gdl pins` shows no unexplained move, and is a do-not-auto-merge path (`gdl dnam` flags it).
**A fingerprint differs between runs or compilers:** never a flake — a determinism bug (libm, an FMA, an unordered container, wall-clock time); it blocks the merge.
**A check fails intermittently:** re-run once; a second failure is real. Note a pass-on-retry flake in the PR body.
**A Copilot review appears or a `copilot/*` PR exists:** a Copilot review on its own is not a gate and is never waited for; read it only as an ordinary comment if one is already there. Leave `copilot/*` PRs alone unless the owner asks.
**A concurrent session holds the tree or an open PR:** adopt its PR rather than doing nothing; use a `git worktree` *inside* the checkout (`.worktrees/<branch>`, listed in `.git/info/exclude`), never in `/tmp`. In a headless dispatch that owns its clone, use the clone directly. Name scratch files uniquely (`gdl scratch`).
**A review comment is a false positive:** reply with evidence; do not apply it.
**A transient `gh` network error:** retry once or twice before treating it as blocked.
**The sign-off hook rejects a call:** fix the body (`gdl signoff`), keep the literal absolute `--body-file` path, retry; never chain `gh` after another command to dodge it.
**`gh pr create` says to push first after a successful push:** the clone's fetch refspec is restricted (`git config --get-all remote.origin.fetch`); pass `--head <branch>`.
**Branch behind `BASE` or conflicted at Phase 8:** `git fetch origin && git rebase origin/BASE`, re-run **the whole** `gdl anchor` (not one step), then
```bash
git ls-remote origin refs/heads/<branch>   # full 40-char SHA for the lease
git push origin <branch>:<branch> --force-with-lease=<branch>:<full-40-char-sha>
```
`(stale info)` has three causes — a restricted fetch refspec, an abbreviated SHA, a real concurrent push; only the last means back off, and only after re-reading the full SHA with `git ls-remote`. Never fall back to plain `--force`. Unresolvable conflicts: comment by file, close the PR, delete the branch, return to Phase 1.
**Two issues conflict mid-implementation:** finish the further-along one; note the other.
**Cycle exceeds the abort budget** (~500 tool calls or ~200k tokens without converging): mark the PR draft (`gh pr ready --undo`) or push a `WIP:` commit, file `Abort budget exceeded on <branch>` on `SKILL_REPO` (issues in scope, files modified, where it stalled, what to try next), and exit — restart in a fresh session.
**No issues and no improvements found:** report what was checked (the `gdl` verdicts count) and end the loop.

---

## What still needs judgment (an LLM or a person)

Everything else above is a `gdl` command or CI. These steps are left to judgment because they have
no single right answer a script could check:
- choosing which issues to take, batching them, and recording why others were skipped;
- reading code to localize an issue and to confirm its behavioural claims;
- writing the change, its tests and its docs; choosing mutations that prove a test can fail;
- deciding whether a moved pin is explained by the change, and writing that reason;
- the rubric items that read the diff: scope, tests-new, issue resolution, invented rationale,
  design decisions, sibling structure, and whether docs prose still matches behaviour;
- judging visuals and feel (screenshots, frames, a played session);
- answering review comments, and writing PR bodies, issues and the self-audit in plain, passive,
  private-safe English (the scripts check the sign-off, first person, repo names and banned terms,
  not the meaning).
