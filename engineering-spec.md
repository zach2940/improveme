# Engineering Spec — One-Shot Workflow Agent (workflow-recorder)

Original hackathon spec: https://docs.google.com/document/d/1pBNMp--dQCktotaQ7rveurylwlifugOKmd09bp20p3A/edit?tab=t.0#heading=h.fs69doer5fur

Computer Use Hackathon, July 11–12 2026 · Track 02 (Browser Use) · built on H Company Holo3.1

## 1. Problem & pitch

Feed the agent a single full-day screen recording. It:

1. Segments the footage into distinct workflows (app switches, idle gaps, task-type shifts as segmentation signals).
2. Infers each segment as a generalizable routine (one-shot demonstration → routine, not a coordinate macro).
3. Replays any inferred routine — on a schedule or on demand with parameters filled in — across the same messy web UIs.
4. Re-localizes itself when the UI changes, because each replayed step is a live natural-language instruction to Holo, not a recorded click.

Scope is deliberately narrow: **one day, one session, LLM-based segmentation.** No multi-day pattern mining, no recommendation model — that version was rejected as unbuildable in the hackathon window.

## 2. Target workflows (demo set, fixed before build)

1. ~~Copy travel bookings/visa details from Gmail into the master travel sheet.~~
   **Replaced with: flight price checker** (Google Flights, no auth needed). Gmail
   auth turned out to require either a macOS browser-profile upload (confirmed
   broken — Keychain-encrypted cookies don't survive the transfer to the cloud
   sandbox) or local desktop mode driving a real logged-in account with no
   isolation. Flight price checking hits the same "read rendered page state,
   no clean API" thesis without either tradeoff, so it's the safer demo choice.
2. Work summarizer (digest of the day/inbox).
3. DM leads on LinkedIn.

## 3. System architecture

Two-tier split:

- **Orchestrator ("brain")** — decides *what* to do and *when*. Owns segmentation, routine inference, scheduling, and parameter injection at replay time.
- **Holo ("eyes and hands")** — executes each step against the live UI: reads rendered screen state, clicks, types. This is also the answer to "why not just use an API/MCP" — steps like "read the current deploy status off the dashboard" or "summarize this inbox thread" have no clean structured endpoint.

### Components

| # | Component | Owner | Responsibility |
|---|---|---|---|
| 1 | `improveme` CLI | Ishita | User-facing entrypoint. Wraps Claude + Holo. Presents yes/no/schedule options for each inferred routine before it runs unattended. |
| 2 | Screen recording → workflow parser | Ashu | Ingests the raw recording, produces an event timeline, segments into per-task chapters, emits routine JSON (the contract Holo consumes). |
| 3 | Holo API command layer | Zach | Tests and tunes the Holo API command surface — translating routine JSON steps into live Holo instructions, validates against real target UIs, iterates on prompt/command reliability. |

### Data contract (routine JSON)

Needs to be nailed down early since it's the interface between components 2 and 3:

- Segment metadata: start/end timestamp, inferred task label, source app(s).
- Ordered step list, each step as a **natural-language instruction** (not a coordinate), plus any extracted parameters (e.g. sheet name, recipient, date range).
- Replay triggers: schedule (cron-like) vs. on-demand with parameter overrides.

**Resolved: where instruction-building lives.** The orchestrator (component 1,
`improveme`) owns turning a routine's ordered steps + params into the single
instruction string handed to Holo — that's its job per the architecture split
above ("decides *what* to do"). Component 3's `HoloAgent` (`improveme/clients/holo/holo_agent.py`)
takes only a plain instruction string in `run(workflow: str)`; it has no
Workflow-aware logic and doesn't know about routine JSON's shape. Keeps the
Holo layer a thin, swappable executor and the routine→instruction translation
in one place the CLI owns and can iterate on independently.

## 4. Build phases (~28 hrs incl. buffer)

- **Ashu** — Claude screen-recording parser → event timeline → segmentation → routine JSON.
- **Ishita** — CLI (`improveme`): wraps Claude + Holo, yes/no/schedule UX.
- **Zach** — Holo API testing: validate routine JSON steps execute reliably against target sites (Gmail, travel sheet, LinkedIn), tune for self-healing behavior when layout changes.

## 5. Demo script (2 min)

1. 0:00–0:20 — Problem statement: "Every morning I manually check these 3 sites. Here's me doing it once."
2. 0:20–0:45 — Show inferred routine JSON: "the agent watched that one session and extracted this general workflow."
3. 0:45–1:30 — Live unattended replay next "morning": Holo visibly navigating each dashboard, reading status, no hardcoded clicks.
4. 1:30–1:50 — Digest output landing in Slack/email.
5. 1:50–2:00 — Self-healing beat: "each step is a live instruction to Holo3.1, not a recorded click, it survives layout changes" — show the changed-UI recovery clip if captured.

## 6. Judging-criteria coverage

- **Technicity (20%)** — one-shot inference from a single session + natural-language replay, not coordinate macros.
- **Creativity (20%)** — contrast against HoloTab's user-authored "Routines": ours are AI-inferred, not manually defined.
- **Usefulness (20%)** — this is Zach's actual daily workflow; still useful after the weekend.
- **Demo (20%)** — three visual beats: routine JSON, live unattended replay, self-heal moment. Don't bury them.
- **Track Alignment (20%)** — explicitly state why no API/MCP replaces this: reading rendered dashboard state and summarizing an inbox thread have no clean structured endpoint.

## 7. Risks / open items

- Segmentation quality on a real, messy full-day recording is unvalidated — worth an early smoke test on Ashu's side before Zach depends on routine JSON shape.
- Holo reliability on Gmail/LinkedIn UIs (dynamic layouts, auth walls) is the main technical risk for Zach's workstream — budget time for retries/self-heal tuning, not just happy-path scripting.
- Scheduling mechanism for unattended replay (component 1) isn't specified yet — needs a decision (cron, launchd, in-app timer) before the CLI can offer "schedule" as an option.
