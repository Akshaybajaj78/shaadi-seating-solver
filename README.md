# Shaadi Seating Solver

Winter Hacks 2026 · team code4DNXFE

A wedding seating planner that seats every guest, keeps the two feuding uncles apart,
puts the grandparents near the heater, gives wheelchair users room, lets you pin
whoever you want to a table, tunes the trade-offs with sliders, prints table cards,
and re-solves when a late RSVP arrives without reshuffling the whole wedding.

## The hard part

Seating a wedding is a constraint problem with two faces:

- **Hard constraints** that must never break: table capacity, wheelchair slots, "apart" pairs.
- **Soft preferences** worth trading off: warmth for the elderly, draught avoidance, families
  together, balanced tables, and *minimal churn* when the plan changes.

The solver uses a greedy family-block warm start, then simulated annealing over
guest swaps and table moves. Hard constraints include pins ("Chachi sits here, no
argument"). Soft preferences are weights the couple can tune: warmth, family
closeness, and stability. The churn weight makes a re-solve keep almost everyone in
their seat: only the guests whose seats are actually needed move.

## Layout

```
backend/
  seating/
    models.py         Guest / Table / Rule
    solver.py         evaluate() + solve() (annealing, pins, tunable weights)
    seed.py           the demo wedding (~126 guests, 14 tables, feuding uncles)
    api.py            zero-dependency dev server (stdlib http.server)
    lambda_handler.py AWS Lambda adapter backed by DynamoDB
  tests/              9 unittest cases
frontend/
  index.html, app.js, styles.css   no build step; deploys as static files
infra/
  template.yaml       AWS SAM: DynamoDB, Lambda, HTTP API, Step Functions
  samconfig.toml      deploy defaults (ap-south-1)
  statemachine/solve.asl.json
amplify.yml           Amplify Hosting build spec (static frontend)
.github/workflows/    CI: solver tests + frontend syntax check
DEPLOY.md             step-by-step AWS + Amplify guide
SUBMISSION.md         pitch, demo shot list, hackathon checklist
```

## Run it locally

No dependencies, just Python 3.11+:

```sh
cd backend
python3 -m seating.api
```

Open <http://127.0.0.1:8000>, press **Solve seating**, drag a guest onto a table to
pin them, move the sliders, and add a late RSVP to watch only a handful of guests move.

## Tests

```sh
cd backend
python3 -m unittest discover -v
```

## Deploy to AWS

Backend (needs AWS CLI + SAM CLI configured):

```sh
cd infra
sam build
sam deploy --guided
```

This creates the DynamoDB table, the Lambda behind an HTTP API and the Step Functions
state machine. Then host `frontend/` on **Amplify Hosting** (or S3 + CloudFront) and
rewrite `/api/*` to the API URL from the SAM outputs.

## Demo script (for the submission video)

1. Open the app: 126 guests, 14 tables, nobody seated yet.
2. Press **Solve seating**: the chart fills in, the scoreboard shows comfort and 0 conflicts.
3. Point out the feuding uncles at separate tables and the grandparents by the heater.
4. Add "Aunt Minakshi" as a late RSVP: the plan updates, and only a few seats are marked moved.
5. Close on the scoreboard: same wedding, one new guest, nearly everyone stayed put.

## Roadmap after the hackathon

- Multiple candidate plans side by side (compare score, churn and comfort).
- Real auth and multi-event support (Cognito + Amplify).
- QR-coded table cards and a PDF export.
- Guest RSVP import from a spreadsheet.
