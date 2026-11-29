# PHC ReportReady

A voice-first report readiness service for Marathi, Hindi, and English patients.

## Run

```sh
docker compose up --build -d
```

Open:
- Patient: http://localhost:8080/
- Staff: http://localhost:8080/staff
- Status: http://localhost:8080/status

No `.env` or API key is required for core use.

## Test

```sh
docker compose down -v
docker compose up --build -d
docker compose run --rm backend pytest
bash scripts/check_secrets.sh
```

## 2-minute demo

1. Open the patient screen and press Start Call.
2. Say “Majha blood test report aala ka?”
3. Say “4,521.” Then say “Yes.”
4. Hear or read the ready result for 4521.
5. Open Staff and mark 4522 Ready.
6. Start another call and confirm 4522 is now ready.
7. Open Status to show feature-key states.

## Key-not-set behaviour

The LLM fallback, voice-note transcription, and phone line are optional. Without keys, status is grey and reports `key_not_set`. The core patient and staff flows continue normally.

## Integrations

- Sarvam AI/Bhashini: add the transcription key and implement the provider call behind `POST /api/voice-note`.
- Twilio/Exotel: set the provider and auth token; forward calls to `POST /api/telephony/webhook`.
- LLM: set `LLM_API_KEY` and `LLM_MODEL` to enable an optional fallback.

## How Wispr Flow was used

**TODO: Add the exact device setup and demonstration notes.**

**TODO: Record which language was selected in Flow during the demo.**

**TODO: Add screenshots or a short note about dictation behavior.**

Wispr Flow is expected to type dictation into the focused patient text area. It has no API call or key in this project.

## Limitations

- Browser speech is used for spoken replies.
- Device voice availability varies. Marathi speech uses an installed Marathi voice, or falls back to Hindi when available; captions remain visible.
- Optional integrations are stubs when keys are absent.
- Names and phone numbers are not stored.
