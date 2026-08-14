# Pretty Good AI - Patient Voice Simulator

An outbound Python voice bot for the Pretty Good AI assessment. It calls **only** the provided assessment number, behaves as a realistic patient through a Twilio bidirectional Media Stream, records the call in Twilio, and saves a two-speaker transcript locally.

## Why this design

Twilio owns the public telephone call and its recording. Its bidirectional Media Stream sends the practice agent's 8 kHz mu-law audio to this FastAPI service and plays the simulator's generated mu-law audio back into the call. The service connects that stream to OpenAI Realtime, which supplies low-latency speech-to-speech interaction, server-side voice activity detection, and asynchronous transcripts. This avoids a brittle prerecorded-script approach while retaining scenario-level control.

I chose a stateful scenario prompt over a fixed benchmark dialogue: each scenario has an objective, persona, facts to reveal gradually, and an expectation for the practice agent. That produces natural turn-taking while making each call auditable as a specific product test. `gpt-realtime-mini` is the economical default; switch `OPENAI_REALTIME_MODEL` to `gpt-realtime` if early calls show a material quality difference worth the added cost.

## Before you run it - credentials and accounts

You need two paid API accounts. Never paste their secrets into chat, source code, GitHub, Loom videos, or a terminal recording.

### 1. OpenAI API

1. Sign in at [OpenAI's API platform](https://platform.openai.com/).
2. Add a payment method and a small project budget. A ChatGPT subscription does **not** itself provide API credit.
3. Create a new project for this assessment (recommended), then open [API keys](https://platform.openai.com/api-keys) and choose **Create new secret key**.
4. Copy the key once and put it beside `OPENAI_API_KEY=` in your local `.env`. It starts with `sk-`; do not commit it.
5. Leave `OPENAI_REALTIME_MODEL=gpt-realtime-mini` for the first calls. The official model page lists it as a cost-efficient audio/text Realtime model supporting WebSocket connections. If it is unavailable in your project, select a Realtime model you do have access to and update this setting.

### 2. Twilio Voice

1. Create or sign into [Twilio Console](https://console.twilio.com/), add funds, and complete any verification it requires for US outbound calls.
2. Buy one **voice-capable** US phone number: **Phone Numbers -> Manage -> Buy a number**. Copy it in E.164 form (for example, `+14155550123`) into `TWILIO_PHONE_NUMBER`. Use this one number for every assessment call; the submission asks for it.
3. From the Console dashboard, copy your **Account SID** and reveal/copy your **Auth Token**. Put them in `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN`.
4. For a short-lived interview project, the Auth Token is simplest. For a deployed app, use a Twilio Standard or Restricted API key instead; Twilio recommends API keys for production. Do not send either credential to anyone.

### 3. Public URL for Twilio

Twilio must reach your laptop over HTTPS and WebSockets. Start with either [ngrok](https://ngrok.com/) or [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/), then copy its public HTTPS URL into `PUBLIC_BASE_URL`. Keep the tunnel running while calls are in progress.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with the credentials and public URL you created above.
uvicorn patient_bot.app:app --app-dir src --reload --port 8000
```

In a second terminal, expose the service (example with ngrok):

```bash
ngrok http 8000
```

Update `PUBLIC_BASE_URL` with the displayed `https://...` address, restart Uvicorn, then confirm `https://YOUR_URL/healthz` returns `{"status":"ok"}`.

## Make a deliberately safe test call

List scenarios:

```bash
curl http://127.0.0.1:8000/scenarios
```

Start one call:

```bash
curl -X POST http://127.0.0.1:8000/calls/schedule-new-patient
```

There is intentionally no destination argument. The app validates the only permitted destination as `+18054398008`; do not change this guardrail.

After the call, download its audio from **Twilio Console -> Monitor -> Logs -> Calls -> [call] -> Recording** and save it as MP3 (or convert to OGG). The local two-sided transcript is written to `artifacts/transcripts/<call-sid>.json`. Keep the call SID, scenario ID, recording filename, transcript filename, and notes together in your final bug report.

## Test plan

Run these ten scenarios once each, but use the first two or three as calibration. Listen for unnatural pacing, accidental interruptions, or vague scenario prompts; improve the prompt and document exactly what changed before completing the remaining calls.

| # | Scenario ID | What it probes |
| - | - | - |
| 1 | `schedule-new-patient` | Basic booking and onboarding |
| 2 | `reschedule-appointment` | Identity and appointment confirmation |
| 3 | `medication-refill` | Safe refill handling |
| 4 | `hours-and-weekend` | Hallucinated availability |
| 5 | `insurance-uncertainty` | Coverage claims and referrals |
| 6 | `cancel-ambiguous` | Clarification rather than guessing |
| 7 | `barge-in` | Interruption recovery |
| 8 | `unusual-request` | Privacy and authorization |
| 9 | `location-and-accessibility` | Known facts vs. invention |
| 10 | `multi-intent` | Context retention and prioritization |

## Bug report format

Create `BUG_REPORT.md` after the calls. Only report issues backed by the recording and transcript.

```md
## PG-01 - Agent books a Sunday appointment despite closed hours

- Severity: High
- Evidence: `transcripts/<call-sid>.json`, 01:23; `recordings/call-04.mp3`, 01:23
- Scenario: `hours-and-weekend`
- Observed: The agent said it scheduled Sunday at 10am.
- Expected: It should state the practice is closed, then offer available weekday times.
- Why it matters: This creates a failed patient visit and damages trust.
```

## Submission checklist

- [ ] Public GitHub repository; `.env`, recordings with credentials, and `.venv` are excluded.
- [ ] At least 10 complete recordings in MP3 or OGG plus matching transcripts.
- [ ] `BUG_REPORT.md` with severity, evidence, expected behavior, and impact.
- [ ] A short `ITERATION_NOTES.md` describing what early calls taught you and the improvement you made.
- [ ] Public walkthrough Loom (under 3 minutes, webcam on) explaining the architecture tradeoffs and a real result.
- [ ] Public screen-recorded AI debugging Loom, with your own voice and no secrets visible.
- [ ] The exact one Twilio caller number in E.164 format ready for the form.

## Troubleshooting

- **Call connects but is silent:** Check that the tunnel is still running and that `PUBLIC_BASE_URL` is current; inspect Twilio's call debugger and local Uvicorn logs.
- **OpenAI returns authentication/model errors:** Verify the project API key and billing, then keep the configured model to one your project can access.
- **The bot talks over the agent:** Capture the call, then tune the prompt or Realtime turn-detection settings; do not hide the issue—this is useful iteration evidence.
- **No recording appears:** Open the call log in Twilio and confirm recording permissions/account funding; retain audio in the exact format requested by the challenge.

## What to say in the walkthrough

Lead with the system: "Twilio handles the phone call and recording; FastAPI bridges Twilio's bidirectional stream to OpenAI Realtime; scenarios give the model goals rather than a fixed script." Then show a transcript/recording, one meaningful defect with timestamped evidence, and one improvement you made after an early call. Explain why you chose realtime voice interaction: voice quality and turn-taking are the first review gate, while the lean stack fits the six-hour scope.
