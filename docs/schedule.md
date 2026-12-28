# Schedule

Dates for every phase and step, the rules for keeping them, and a log of how the plan
holds up. The board is the source of truth for status:
[pitwall project](https://github.com/users/Ekanth-Sai/projects/1). Milestones carry the phase
due dates. Each phase has a parent issue (#164 to #175) whose sub-issues are its steps, in the
order they are done; a step split into parts (P0.7, P1.3) has the parts as its own sub-issues.

## How the dates were set

- **Capacity:** about 15 h a week, in 1-week sprints, Monday to Sunday. W1 starts Mon Nov 2 2026.
- **Planned load:** about 12 h a sprint, i.e. 80% of capacity. The other 3 h absorb slips
  without moving dates.
- **Estimates:** calibrated on the pace so far: P0.1 to P0.7d took about 30 h, and a well-scoped
  step is 4 to 6 h. The total is about 740 h.
- **Holidays:** the two Dec 21 to Jan 3 sprints count as half each.
- **Buffers:** two whole empty sprints, W28 (May 10 to 16 2027) and W53 (Nov 1 to 7 2027).
- **A step's date** means "merged by the Sunday of that sprint" (P0 has daily targets).

## Phases

```mermaid
gantt
    title "Phase windows (due on the last Sunday)"
    dateFormat YYYY-MM-DD
    axisFormat %b %y
    section "Foundations"
    "P0 Setup and outline"        :p0, 2026-10-26, 2026-11-15
    "P1 Static replay"            :p1, 2026-11-16, 2026-12-13
    "P2 Event log"                :p2, 2026-12-14, 2027-02-07
    "P3 Processors and state"     :p3, 2027-02-08, 2027-03-28
    "P4 API and WS gateway"       :p4, 2027-03-29, 2027-05-09
    "Buffer W28"                  :crit, b1, 2027-05-10, 2027-05-16
    section "Product"
    "P5 Full frontend"            :p5, 2027-05-17, 2027-07-11
    "P6 Observability and deploy" :p6, 2027-07-12, 2027-08-22
    "P7 Data quality"             :p7, 2027-08-23, 2027-09-26
    "P8 Live ingest (v1.0.0)"     :p8, 2027-09-27, 2027-10-31
    "Buffer W53"                  :crit, b2, 2027-11-01, 2027-11-07
    section "ML and extras"
    "P9 ML"                       :p9, 2027-11-08, 2028-01-30
    "P10 Inference engine"        :p10, 2028-01-31, 2028-02-27
    "P11 Extras"                  :p11, 2028-02-28, 2028-04-09
```

| Phase | Sprints | Window | Due (Sun) | Release |
|---|---|---|---|---|
| P0 Setup + outline | W1–W2 | Nov 2 – Nov 15 2026 | **Nov 15 2026** | v0.1.0 |
| P1 Static replay + demo | W3–W6 | Nov 16 – Dec 13 | **Dec 13 2026** | v0.2.0 (first public link) |
| P2 Event log | W7–W14 | Dec 14 – Feb 7 2027 | **Feb 7 2027** | v0.3.0 |
| P3 Processors + state | W15–W21 | Feb 8 – Mar 28 | **Mar 28 2027** | v0.4.0 |
| P4 API + WS gateway | W22–W27 | Mar 29 – May 9 | **May 9 2027** | v0.5.0 |
| *buffer* | W28 | May 10 – 16 | | |
| P5 Full frontend | W29–W36 | May 17 – Jul 11 | **Jul 11 2027** | v0.6.0 |
| P6 Observability + deploy | W37–W42 | Jul 12 – Aug 22 | **Aug 22 2027** | v0.7.0 |
| P7 Data quality | W43–W47 | Aug 23 – Sep 26 | **Sep 26 2027** | v0.8.0 |
| P8 Live ingest | W48–W52 | Sep 27 – Oct 31 | **Oct 31 2027** | **v1.0.0** |
| *buffer* | W53 | Nov 1 – 7 | | |
| P9 ML | W54–W65 | Nov 8 – Jan 30 2028 | **Jan 30 2028** | v1.1.0 |
| P10 Inference engine | W66–W69 | Jan 31 – Feb 27 | **Feb 27 2028** | v1.2.0 |
| P11 Extras | W70–W75 | Feb 28 – Apr 9 | **Apr 9 2028** | v1.3.0 |

**Calendar risk:** P8.6 needs a live F1 weekend in W51 (Oct 18 to 24 2027). At the P7 review
(Sep 26 2027), check the 2027 calendar and swap W51 and W52 if needed. If P8.1 picks a paid live
source, budget for it then.

## Sprints

The steps due by each sprint's Sunday. P0 has daily targets because it was in progress when the
schedule was set.

| Sprint | Dates | Steps |
|---|---|---|
| W1 | Nov 2–8 2026 | 0.7e Tue 3 · 0.7f Thu 5 · 0.7g review + PR Sun 8 |
| W2 | Nov 9–15 | 0.8 Wed 11 · 0.9 Fri 13 · 0.10 Sun 15 → v0.1.0 |
| W3 | Nov 16–22 | 1.1, 1.2 |
| W4 | Nov 23–29 | 1.3, 1.4 |
| W5 | Nov 30 – Dec 6 | 1.5, 1.6, 1.7 |
| W6 | Dec 7–13 | 1.8 → 1.9 → 1.10, 1.R |
| W7 | Dec 14–20 | 2.1, 2.2 |
| W8–9 | Dec 21 – Jan 3 (half) | 2.3, begin 2.4 |
| W10 | Jan 4–10 2027 | 2.4, 2.5 |
| W11 | Jan 11–17 | 2.6 |
| W12 | Jan 18–24 | 2.7, 2.8 |
| W13 | Jan 25–31 | 2.9, 2.10 |
| W14 | Feb 1–7 | 2.11, 2.12, 2.R |
| W15–W20 | Feb 8 – Mar 21 | 3.1 to 3.6, one a sprint |
| W21 | Mar 22–28 | 3.7, 3.8, 3.9, 3.R |
| W22 | Mar 29 – Apr 4 | 4.1, 4.2 |
| W23 | Apr 5–11 | 4.3 |
| W24 | Apr 12–18 | 4.4, 4.5 |
| W25 | Apr 19–25 | 4.6, 4.7 |
| W26 | Apr 26 – May 2 | 4.8 |
| W27 | May 3–9 | 4.9, 4.10, 4.R |
| W28 | May 10–16 | *buffer* |
| W29–W32 | May 17 – Jun 13 | 5.1 to 5.4, one a sprint |
| W33 | Jun 14–20 | 5.5, 5.6 |
| W34 | Jun 21–27 | 5.7, 5.8 |
| W35 | Jun 28 – Jul 4 | 5.9, 5.10 |
| W36 | Jul 5–11 | 5.11, 5.12, 5.R |
| W37 | Jul 12–18 | 6.1, 6.2 |
| W38 | Jul 19–25 | 6.3, 6.4 |
| W39 | Jul 26 – Aug 1 | 6.5 |
| W40 | Aug 2–8 | 6.6 |
| W41 | Aug 9–15 | 6.7, 6.8, 6.9 |
| W42 | Aug 16–22 | 6.R → 6.10 |
| W43 | Aug 23–29 | 7.1 |
| W44 | Aug 30 – Sep 5 | 7.2, 7.3 |
| W45 | Sep 6–12 | 7.4, 7.5 |
| W46 | Sep 13–19 | 7.6 |
| W47 | Sep 20–26 | 7.7, 7.8, 7.9, 7.R |
| W48 | Sep 27 – Oct 3 | 8.1, 8.2 |
| W49 | Oct 4–10 | 8.3 |
| W50 | Oct 11–17 | 8.4, 8.5 |
| W51 | Oct 18–24 | 8.6 field test (practice session, then race) |
| W52 | Oct 25–31 | 8.7, 8.8, 8.R → v1.0.0 |
| W53 | Nov 1–7 | *buffer* |
| W54–W59 | Nov 8 – Dec 19 | 9.1 to 9.6, one a sprint |
| W60–61 | Dec 20 – Jan 2 2028 (half) | 9.7 |
| W62–W64 | Jan 3–23 | 9.8, 9.9, 9.10, one a sprint |
| W65 | Jan 24–30 | 9.11, 9.12, 9.R |
| W66 | Jan 31 – Feb 6 | 10.1 |
| W67 | Feb 7–13 | 10.2 |
| W68 | Feb 14–20 | 10.3, 10.4 |
| W69 | Feb 21–27 | 10.5, 10.6, 10.7, 10.R |
| W70–W72 | Feb 28 – Mar 19 | 11.1, 11.2, 11.3, one a sprint |
| W73 | Mar 20–26 | 11.4, 11.5 |
| W74 | Mar 27 – Apr 2 | 11.6 |
| W75 | Apr 3–9 | 11.7, 11.R → v1.3.0 |

## Rules

```mermaid
flowchart LR
    A["Monday: review, retro, planning"] --> B["Pull next sprint's issues into the Sprint field"]
    B --> C["Work from the Doing column"]
    C --> D["PR with Closes #N, squash-merged"]
    D --> E["Issue closes, board moves it to Done"]
    E --> C
    C -->|"sprint goal met early"| F["Pull the next issue into this sprint"]
    F --> C
```

- **Monday, about 45 min** (the week's first session, for the sprint that ended on Sunday; the
  rule from Dec 14, after four reviews in a row slipped from Sunday to Monday):
  - *Review:* demo what merged last sprint.
  - *Retro:* three lines, keep / stop / try.
  - *Planning:* pull the next sprint's issues into the new iteration.
  - Log planned and actual hours below.
- **No daily meeting.** The board is the standup: each session starts from the Doing column.
- **Ready** = the issue has a DoD checklist and an estimate. **Done** = the Definition of Done in
  [design/README.md](design/README.md), plus the PR merged and the issue closed by `Closes #N`.
- **Finishing early:** pull the next issue into the current sprint. Its due date doesn't move.
- **Slips:**
  - A step over 2× its estimate gets split.
  - A phase that misses its date uses the next buffer first.
  - Re-forecast (shift every later date) only at a phase review, never mid-sprint.
  - Velocity under 80% of plan for 2 sprints in a row → re-forecast.
  - Features are never cut, only moved.
- **Recalibrate after W3:** compare real hours to the estimates, and adjust P1 onwards if they're
  off by more than 25%.
- **At each phase review**, also check the held-back dependencies: `pnpm view typescript-eslint
  peerDependencies` (can TypeScript move?) and whether `.nvmrc` should move up, taking `@types/node`
  with it ([design/frontend.md](design/frontend.md#decisions), decisions 1 and 12).
- **Merging:** squash only (enforced in the repo settings); branches are deleted on merge.

## Velocity log

Planned is the sum of the sprint's estimates. Actual is filled in at the Monday review.

| Sprint | Planned | Actual | Done | Notes |
|---|---|---|---|---|
| W0 (Oct 26 – Nov 1) | – | ~30 h (P0.1 to P0.7d) | P0.1–P0.6, P0.7a–d | before the schedule; used to calibrate the estimates |
| W1 (Nov 2–8) | 11 h | ~15 h (rough) | P0.7e–g, P0.8, P0.9, P0.10 (v0.1.0), P1.1, P1.2: 36 h of estimates | goal met on day 1; pulled in all of W2 and W3; Phase 0 shipped 11 days early |
| W2 (Nov 9–15) | 12 h | 7.3 h (logged) | P1.3 (#177); P1.4a committed, P1.4b started | W2's own steps already done; pulled in P1.3 (6 h) and P1.4 (6 h) from W4; review held a day late (Nov 16) |
| W3 (Nov 16–22) | 13 h | 3.1 h (logged) | P1.4 (#182), closing #19 and #178–#180; P1.5a committed | every step due by W4 merged, about 2 weeks early; P1.6 not started; review held a day late (Nov 23) |
| W4 (Nov 23–29) | 7 h (9 h with stretch) | 7.2 h (logged) | P1.5 (#189), closing #20; P1.6 (#194), closing #21 and its sub-issues | goal met by Nov 24; stretch not started; review held a day late (Nov 30) |
| W5 (Nov 30 – Dec 6) | 8 h (11 h with stretch) | 5.4 h (logged) | P1.7 (#203), closing #22 and #198; P1.8 (#208), closing #23 and #204 | goal met on Dec 1; stretch not started; P1.11, P1.9, P1.10 and P1.R pulled in on Dec 3 but not started; review held a day late (Dec 7) |
| W6 (Dec 7–13) | 8.5 h | 5.6 h (counted: 5 h 33 min) | P1.11 (#218); P1.9 (#219), the demo is live; P1.10 (#220); P1.R (#221), v0.2.0 tagged Dec 14; the Dependabot queue (#211, #213, #216, #217) | write-up and release finished a day after their Dec 13 date; one lump of time, not per session; review held Mon Dec 14 |
| W7 (Dec 14–20) | 4 h (10 h with stretch) | 6 h (4.2 h logged: 250 min; the rest estimated for the untimed work) | P2.1 (#223), P2.2 (#228); P2.3a and P2.3b committed, P2.3c drafted; hardening PR #231 (untimed) | goal and stretch both met on Dec 14; the rest of the week went to P2.3 (due Dec 27); review held Mon Dec 21 |
| W8 (Dec 21–27) | none (half-week) | 6 h (estimated; the timer was off) | P2.3 (#39) finished: 2.3c, 2.3d, 2.3e, code-review fixes; PR #243 open; OpenF1 live-data research, P8.1 comment (#105) | P2.3 was due Dec 27 and is done, merge pending; P2.4 not started; review held Mon Dec 28 |

### Retros

**W1** (Nov 8)
- **Keep:** drafting in scratch, then `diff -r` against it, which caught every typo before CI did;
  `/code-review high` before each PR, which found two real gaps (Dependabot could bypass the 7-day
  release-age rule, and an ESLint pattern typo meant no file was linted).
- **Stop:** typing configuration files by hand. YAML and config cost the most time and teach the
  least; one typo silently turned ESLint off. From P1.3, Claude writes config and boilerplate, and
  the TypeScript and React that carry the concepts are typed by hand.
- **Try:** Prettier with format-on-save in VS Code; `pnpm format` before asking for a check;
  checking a tool's release age before pinning it (pnpm 12.18 was 3 days old).
- **Calibration, first data point:** about 36 h of estimates took about 15 h, so estimates may be
  roughly 2× too high. The hours are a rough recollection, so from W2 they are logged per session;
  the W3 recalibration rule decides whether later dates move.

**W2** (Nov 16, a day late)
- **Keep:** drafting in scratch and mutation-testing the new code, which found a weak test (a `<=`
  mutant in the cursor check survived until the gap test was strengthened); splitting a step into
  sub-issues with a commit per part.
- **Stop:** letting the Sunday review slip; this one went unnoticed until Monday.
- **Try:** a Sunday-evening phone reminder for the review; keep logging time per session.
- **Velocity:** 7.3 h of 12 h planned (61%), the first sprint under 80%. The re-forecast rule needs
  two in a row, and P1.4 isn't due until Nov 29, so dates stay.
- **Calibration, second data point:** P1.3 took about 5.3 h against its 6 h estimate. The frontend
  estimates hold; W1's "2× too high" came from Python and configuration that were already familiar.
  At the W3 recalibration, leave the dates as they are unless W3 says otherwise.

**W3** (Nov 23, a day late)
- **Keep:** reading `pnpm check` output to find typos: the tests named the `"` for `:` in the race
  time at once. Sub-issues get the parent's Sprint, Start and Due, so they show on the Roadmap.
- **Stop:** missing the Sunday review: the second in a row, so W2's phone reminder didn't stick.
- **Try:** if Sunday is missed, the week's first session opens with the review, and Claude checks
  for a due review when the timer starts. One read-through of typed files before `pnpm check`:
  three of this sprint's four typos were in a test file, where a matching mistake hid one of them.
- **Velocity:** 3.1 h of 13 h planned (24%), the second sprint in a row under 80%, so the
  re-forecast rule fires. Re-forecasts happen only at a phase review, and every step due by W4 is
  already merged, so dates stay. The risk is the pace: about 23 h of Phase 1 is left (P1.5 ~2,
  P1.6 5, P1.7 4, P1.8 4, P1.9 3, P1.10 4, P1.R 1), which needs about 7.7 h a week to make Dec 13.
  At W3's pace v0.2.0 lands in early January. W4 is planned at a realistic 7 h instead of 13 h.
- **Recalibration (the after-W3 rule):** P1.3 took about 5.3 h and P1.4 about 3.6 h against 6 h
  each: 8.9 h of 12 h, 26% under. Estimates stay: the log counts only typing and review time, not
  Claude's drafting, and smaller estimates would make plans emptier, not truer. Checked again at the
  Phase 1 review (Dec 13).

**W4** (Nov 30, a day late)
- **Keep:** `/code-review high` before the PR: it found a parked car drifting on the curve and a
  2461 km/h teleport in car 3's data, which became the speed and still rules in `CarTrack`.
  Mutation testing, which killed four surviving mutants (the 400/401 km/h edge among them). Asking
  Claude to type the mechanical sub-items ("pls do 6.a") kept the sprint moving.
- **Stop:** leaving the timer running while away: on Nov 24 it ran unattended from 16:35 and had to
  be cut back by hand. Long handovers: one covered several sub-items at once and was too much to
  take in.
- **Try:** say "pause" before stepping away; handovers of one sub-item at a time, the next one
  after "done".
- **Velocity:** 7.2 h of 7 h planned (103%), the first sprint at or over 80% since W1, so the
  under-80% streak ends. About 16 h of Phase 1 is left (P1.7 4, P1.8 4, P1.9 3, P1.10 4,
  P1.R 1): 8 h a week makes Dec 13, close to W4's pace.
- **Calibration:** P1.5 took about 2.5 h for its last ~2 h, and P1.6 about 4.5 h against 5 h.
  Estimates hold.
- **Decisions (Nov 24):** the licence is MIT, applied in P1.8 with the unofficial, non-commercial
  disclaimer. P1.9 deploys to Vercel instead of GitHub Pages: a preview per PR, real security
  headers (CSP) from `vercel.json`, and no `/pitwall/` base path. Issue #24 and this page's wording
  change when P1.9 starts.

**W5** (Dec 7, a day late)
- **Keep:** measuring before fixing. The guess was React's per-frame render, but the frame stats put
  render p95 at 0.3 ms; the real cost was the race-file check at load (407 ms to 22 ms in Firefox,
  399 ms to 72 ms in Chrome). Running the numbers in a second browser showed Firefox's frame-time
  spikes were its coarse clock, not stutter. Mutation testing again found a gap: the render count
  survived `add(0)` until a slow-render test was added.
- **Stop:** fitting the week into one day. Dec 1 had 4.6 h of the 5.4 h, and nothing was logged on
  the other six days, even after four steps were pulled in on Dec 3. Pulling work in grew the plan,
  not the hours. Also the fourth late review in a row: every Phase 1 review has been on a Monday.
- **Try:** hold the review on Monday on purpose, as the week's first session, instead of planning
  for a Sunday that keeps slipping (confirmed Dec 14). On office-heavy weeks, aim for short
  sessions on three days (about 45 min each) rather than one long one, and pull work in only after the week's
  own goal is met *and* there are hours left.
- **Velocity:** 5.4 h of 8 h planned (67%), under 80% after W4's 103%; one sprint, so no
  re-forecast. About 8.5 h of Phase 1 is left (P1.11 0.5, P1.9 3, P1.10 4, P1.R 1), all due Dec 13.
  At W5's pace that's tight. If it slips, the write-up and release move a few days and Phase 2's
  first step (P2.1, design diagrams) absorbs it; the Phase 1 review on Dec 13 decides.
- **Calibration:** P1.7 took about 4.5 h against 4 h. P1.8 took under an hour of typing against
  4 h, because nearly all of it was docs and settings, which Claude writes; its estimate was for
  the old "type everything" workflow. Estimates for docs-heavy steps (P1.10) can be read as
  Claude's time more than the user's.

**W6** (Dec 14, a Monday, on purpose)
- **Keep:** handing the mechanical work to Claude in an office-heavy week (the car key, the deploy)
  *and* still running `/code-review high` on it: it found real bugs in code the user didn't write
  (`toSorted` crashing on Firefox 114, Dependabot PRs running the deploy with no secrets, a CodeQL
  alert in the screenshot script). Checking in a second real browser: Firefox showed the swatches
  coloured on the live site.
- **Stop:** logging the week as one number. 5 h 33 min was counted honestly, but it's one line, so
  P1.9, P1.10 and P1.R have no per-step hours to calibrate against.
- **Try:** start the timer for every session, even 30 minutes. For W7, plan a goal and a stretch as
  in W4, and pull the stretch in only once the goal is merged.
- **Velocity:** 5.6 h of 8.5 h planned (65%), the second sprint in a row under 80% (W5 was 67%).
  The re-forecast rule fires at this phase review. Dates stay, as at W3: Phase 1 shipped on Dec 14,
  a day after its date, so the dates the rule protects held, and the log counts the user's
  typing and review time, not Claude's drafting.
- **Calibration:** about 28.6 h are logged across W2 to W6 (W2 includes the end of Phase 0), for
  Phase 1's 11 steps plus the Dependabot work. Estimates for docs-heavy steps (P1.8, P1.9, P1.10)
  were for the old "type everything" workflow and read better as Claude's time. The Python steps
  of Phase 2 (P2.2 on) are typed by hand again, so the 6 h estimate for P2.2 is kept.

**Phase 1 review** (Dec 14)
- **Delivered:** v0.2.0, a Monza 2024 replay in the browser at
  [pitwall-tan.vercel.app](https://pitwall-tan.vercel.app), with P1.11 added on the way. 186
  frontend and 243 Python tests, both at 100% coverage; 98.0 kB gzipped JS. Details:
  [phases/phase1.md](phases/phase1.md).
- **Dependencies:** typescript-eslint 8.75.0 still asks for TypeScript below 6.1, so TypeScript
  stays at 6.0; `.nvmrc` stays at 22 and `@types/node` on 22's types.
- **Re-forecast:** none (see W6 above). The next check is the Phase 2 review in W14 (Feb 7).
- **Review day:** confirmed as Monday, the week's first session, from this review on.
- **Next:** P2.1 (event log design) in W7; W8 to W9 are half-weeks (Dec 21 to Jan 3).

**W7** (Dec 21, a Monday)
- **Keep:** drafting in scratch and mutation-testing before handing over. For `SegmentWriter` the
  mutants found a test that passed for the wrong reason: `match="closed"` also matched Python's own
  "I/O operation on closed file", so deleting the closed-check went unnoticed until the match was
  tightened.
- **Stop:** running mutation scripts without a `finally` that restores the file. One crashed
  mid-run and the next run saved the mutant as the original; every script restores in `finally` now.
- **Try:** log the untimed work too. The hardening PR (#231) and the phase notes PDFs sit outside
  the 250 minutes, so W7's number is a floor. Counted as 6 h on Dec 28 (an estimate).
- **Velocity:** 4.2 h logged against a 4 h goal; the 10 h stretch was met in 2.7 h of it (P2.1 and
  P2.2 on Dec 14), so the plan was too generous for the Python steps typed with Claude's draft.
  No re-forecast: the next check is the Phase 2 review in W14 (Feb 7).
- **Next:** W8 to W9 are half-weeks (Dec 21 to Jan 3): finish P2.3 (2.3c reader, 2.3d rolling, 2.3e
  docs; due Dec 27), then begin P2.4 (indexes and seek). #230 still needs a sprint.

**W8** (Dec 28, a Monday)
- **Keep:** the code review at `high` before the PR. It found one real bug (a failed append left the
  writer usable and out of step with the file) that 400 passing tests and 100% coverage had missed.
  Mutation testing then caught the one fix I had left untested (Ctrl-C during the header write).
- **Stop:** committing a step's docs without saying so. The 2.3e commit went in unannounced and the
  diff looked missing. Say "committing" before it happens.
- **Try:** start the timer at the first prompt of the day. W8 has no logged time at all, so its 6 h
  is an estimate, and W7's number is a mix of logged and guessed.
- **Velocity:** about 6 h (estimated) for P2.3's five sub-steps. The step was due Dec 27 and was
  finished on time, with the PR open. No re-forecast: the next check is the Phase 2 review in W14 (Feb 7).
- **Next:** merge #243, then P2.4 (indexes and seek, #40). It is due Jan 10 on the board; the plan
  to split it and pull it into W8 to W9 is not confirmed yet. #230 still needs a sprint.
