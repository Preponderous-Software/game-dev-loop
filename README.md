# game-dev-loop

One autonomous development loop for every game, instead of one 550-line copy per game.

- **`game-dev-loop.md`** is the process: triage, work selection, implementation, PR, self-review,
  merge, self-audit. It is a Claude Code skill (`/game-dev-loop`).
- **`bin/gdl`** is the deterministic half of that process. Every step with one right answer is a
  command here, so the skill and a person at a terminal run the same checks and read the same
  verdicts.
- **`configs/<game>.ini`** says what differs between games: repo, base branch, required checks,
  deploys, anchor commands and the output they must print, pinned values, determinism hazards,
  do-not-auto-merge paths, docs and version sources.
- Each game keeps a thin wrapper skill (`<game>-dev-loop`, in its own repo) with the prose only a
  game has: its identity, design decisions, conventions, extra rubric items and docs table. The
  wrapper invokes this loop with its game's config.

The loop never requests or waits for a GitHub Copilot review: green CI plus the posted self-review
is the review.

## Using gdl

Python 3.8+, standard library only; `git`, and `gh` for the GitHub steps.

```bash
bin/gdl games                                  # the bundled game configs
bin/gdl --game sisyphus resolve                # the game's checkout (clones it if none is found)
bin/gdl --game sisyphus triage                 # open PRs + their checks, open issues, stale issues,
                                               # structurally-red workflows, stuck TEMP: reverts
bin/gdl --game sisyphus anchor --changed       # the local build/test anchor for what the branch touches
bin/gdl --game sisyphus hazards                # forbidden patterns in lines the branch adds
bin/gdl --game sisyphus pins                   # fingerprints / golden files / save versions moved?
bin/gdl --game sisyphus docs                   # relative links and images resolve
bin/gdl --game sisyphus version                # version sources agree
bin/gdl --game sisyphus privacy body.md        # every repo named is public; no banned terms
                                               # (private list: ~/.config/gdl/privacy-terms.txt)
bin/gdl --game sisyphus signoff body.md        # body signed, no first person
bin/gdl --game sisyphus gate 42 --branch fix/x # merge gate: every check pass/skipping, required ones passed
bin/gdl --game sisyphus dnam                   # do-not-auto-merge paths and lines
bin/gdl --game sisyphus deploy-watch           # after a merge: the deploy run passed?
bin/gdl validate                               # check every config
```

Exit status is 0 for pass, 1 for a failed check, 2 for a usage or config error, so the commands
compose in scripts and CI. The branch commands (`hazards`, `pins`, `dnam`) compare `HEAD` with its
merge base on `origin/<base>` (`--base REF` to override) in the current directory if it is the
game's checkout, else in the resolved checkout.

## Config

```ini
[game]
name = Sisyphus
repo = Preponderous-Software/sisyphus
base = main                  ; the branch PRs target (not always GitHub's default)
skill_repo = Preponderous-Software/sisyphus-dev-loop
dir = ~/sisyphus             ; preferred checkout; dir_env (SISYPHUS_DIR) overrides it
merge_method = squash
closes_auto = true           ; false when base is not the default branch (issues closed by hand)
branch_types = docs fix polish test

[checks]
required =                   ; one per line; each must be present and pass (skipped is not a pass)
    Rules and tests (Linux)

[deploy]
on_merge = true
workflow = browser.yml
url = https://example.test

[anchor]                     ; NAME = shell command, run in the checkout, in order
rules = cmake -S . -B build-sim && cmake --build build-sim && ctest --test-dir build-sim
game = cmake -S . -B build && cmake --build build && ./build/sisyphus --headless

[anchor.expect]              ; NAME = regex(es) the output must contain (an executed-test count)
rules = 100% tests passed, 0 tests failed out of \d+

[anchor.when]                ; NAME = globs; with --changed the step runs only if the diff matches
game = src/bridge/** app/**

[pins]                       ; NAME = PATH|REGEX-with-one-group (a value) or globs (files)
fingerprint = src/sim/autopilot.h|kPlaythroughFingerprint\s*=\s*(0x[0-9a-fA-F]+)
fixtures = tests/fixtures/**

[hazards]                    ; NAME = GLOB[,GLOB]|REGEX that must not match an added line
libm = src/sim/**|\bstd::(sin|cos)\s*\(

[dnam]
paths = LICENSE CLAUDE.md    ; plus .github/workflows/*, security/, and >50 deleted lines in one file
diff_patterns =              ; regexes; an added or removed line matching one holds the merge
    SISYPHUS_STRATA_REF

[docs]
files = README.md docs/WEB.md

[version]
sources =                    ; PATH:REGEX-with-one-group; all must agree (-SNAPSHOT/.devN ignored)
    CMakeLists.txt:project\(sisyphus VERSION ([0-9.]+)

[privacy]                    ; optional: extra banned terms, and the orgs whose bare OWNER/REPO names are checked
terms = some private codename
owners = Preponderous-Software
```

A game repo can carry its own copy as `.claude/dev-loop.ini`; when it exists, `gdl --game NAME`
uses it instead of the bundled file.

## Adding a game

1. Write `configs/<game>.ini` and run `bin/gdl validate`.
2. Try it on the game: `bin/gdl --game <game> triage`, `anchor`, `docs`, `version`.
3. Create the wrapper skill `<game>-dev-loop.md` (see an existing one) with the game's notes under
   the section names the loop refers to (`## Identity`, `## The game`, `## Phase 1 — triage scan`,
   `## Phase 2 — work selection`, `## Phase 3 — conventions, tests and anchor`,
   `## Phase 4 — rubric`, `## Phase 7 — docs table`, `## Phase 8 — merge`, `## Edge cases`).

## Development

```bash
python3 -m unittest discover -s tests -v
bin/gdl validate
```

CI runs both on every pull request.

## License

MIT; see [LICENSE](LICENSE).
