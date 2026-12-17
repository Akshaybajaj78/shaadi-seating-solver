# Winter Hacks submission pack

Team **code4DNXFE** · project: **Shaadi Seating Solver**

## One-liner

We seat a whole Indian wedding in seconds, keep the feuding uncles apart, put the
grandparents by the heater, and re-solve when a late RSVP arrives without reshuffling
the wedding.

## The 90-second pitch

> Every wedding has the same problem: 120 relatives, 14 tables, one solver-shaped
> headache. Ours is a constraint solver with a wedding planner on top. Hard rules -
> capacity, wheelchair access, the two uncles who must not share a table - can never
> break. Soft wishes - warmth for grandparents, families together, stable seats -
> are weighted sliders the couple can tune. And when Aunt Minakshi RSVPs at the last
> minute, we re-solve with a churn penalty, so almost everyone keeps their seat.
> It runs on AWS: DynamoDB for the event, Lambda for the solver, Step Functions for
> the orchestration, Amplify for the site.

## Why it fits the brief

- Winter + festive theme: a winter wedding, warmth-aware seating, festive card design.
- AWS: DynamoDB, Lambda, HTTP API, Step Functions, Amplify (all in the template).
- The hard part is stated and solved: constraint satisfaction with minimal churn.

## Demo video shot list (2-3 min)

| Time | Shot |
| --- | --- |
| 0:00 | Title + one-liner. Show 126 guests, 14 tables, empty chart. |
| 0:15 | Press **Solve seating**. Chart fills in, scoreboard shows 0 conflicts. |
| 0:40 | Show the feuding uncles at separate tables; grandparents by the heater. |
| 1:00 | Drag a guest onto another table -> pinned 📌, plan re-solves around them. |
| 1:20 | Move the **Warmth** slider up, solve again -> elders cluster near the heater. |
| 1:45 | Add "Aunt Minakshi" as a late RSVP -> only a few seats move (churn penalty). |
| 2:10 | Architecture slide: Amplify -> HTTP API -> Lambda <-> DynamoDB, Step Functions. |
| 2:30 | Close on `python3 -m unittest`: 9 tests green. |

## Checklist (all times IST)

- [ ] Student verification on AWS Builder Center (do it today)
- [ ] Repo pushed to GitHub, CI green
- [ ] AWS stack deployed (`sam deploy`), URL reachable
- [ ] Frontend live on Amplify with the `/api/*` rewrite
- [ ] Demo video recorded and uploaded
- [ ] Submit before **Sunday, Dec 20, midnight IST** (submissions open 8:00 AM)
- [ ] Team code4DNXFE listed on the submission; note that the team can't change
      after submitting

## If the judges ask "what's next?"

Drag-and-drop pins already exist; next are multiple candidate plans with trade-off
sliders, print-ready table cards (already styled), and Cognito for multi-wedding
accounts.
