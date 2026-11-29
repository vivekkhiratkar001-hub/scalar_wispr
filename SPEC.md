You are building "PHC ReportReady" inside this existing git repo (remote: https://github.com/vivekkhiratkar001-hub/scalar_wispr.git). Work autonomously, verify your own work by running it, and commit and push after every stage.

GIT RULES
- Start with `git status`, `git remote -v`, `git branch --show-current` and `ls`. Set origin to the URL above if it is missing. If the remote already has commits, run `git pull --rebase origin <default-branch>` and keep any existing README or LICENSE (extend them, never overwrite).
- Work on the default branch. After each green stage run `git add -A && git commit -m "<message>" && git push origin HEAD`. Never force-push or rewrite history.
- Create `.gitignore` before the first commit: .env, node_modules, __pycache__, .pytest_cache, dist, pgdata, *.log.
- Create `scripts/check_secrets.sh` in Stage 1 and run it before every commit. It must fail if `.env` is staged or any staged file contains a likely real key (e.g. "sk-", "AKIA", or long random strings assigned to *_KEY / *_TOKEN). Only `.env.example` with placeholders may be committed.
- Commit messages: "stage N: <what> (verified: <what you ran>)".
- If git identity or push credentials are missing, stop and tell me the exact command to run (e.g. `git config user.name`, `gh auth login`). Never ask me to paste a token, and never put credentials in files or the remote URL.
- At the end, print the final commit hash, `git log --oneline` and the repo URL.

WORKFLOW
Create CLAUDE.md first (project summary, run and test commands, these rules). Build in four stages. After each stage: run `docker compose down -v`, then `docker compose up --build -d` with NO .env file present, wait until healthy, curl the checks, run `docker compose run --rm backend pytest`, read the logs, fix every error, then commit and push. Do not start a stage until the previous one is pushed.
- Stage 1: docker-compose.yml, Dockerfiles, db, backend GET /api/health and /api/config, frontend shell, .env.example, .gitignore, check_secrets.sh.
- Stage 2: dialogue engine, speech parser, pytest tests, /api/session and /api/turn, seed data.
- Stage 3: patient screen with Wispr Flow input, staff screen, server-sent events, call log, impact counter.
- Stage 4: /status page, optional-integration stubs, README, docs/ARCHITECTURE.md (Mermaid diagram), final full clean-start check.
Operating rules:
- Run autonomously. Do not ask for confirmation between stages. Stop only if blocked (Docker not running, git login missing, or a failure you cannot fix after 3 attempts) and tell me exactly what you need.
- Never claim a check passed unless you ran it in this session and saw the output. After each stage print a 3-line summary: what was built, what you ran, the result.
- Keep scope tight: build only what is listed here. No login system, no extra pages, no libraries you don't need.
- Run everything inside containers. Do not install global packages on my machine.

PRODUCT
A voice-first service where rural Indian patients check whether a medical test report is ready by speaking Marathi, Hindi or English. Users are villagers aged 40-65 with low digital literacy. They travel 5-15 km to a Primary Health Centre only to find the report isn't ready, losing 2-4 hours and Rs 50-150. It should feel like a phone call to a helpful clerk: no login, menus or forms.

HARD REQUIREMENTS
1. Voice-first: the patient gives input only by voice. Voice input is Wispr Flow (hackathon requirement), a dictation tool on the user's device that types speech into the focused text field. It has no API and needs no key, so never try to call one. Spoken replies use the browser's speechSynthesis, and reply text is always shown as captions too.
2. `docker compose up --build` starts everything and shows the main screen at http://localhost:8080 with NO .env, NO keys and NO internet at runtime (after images build). No CDN fonts or scripts.
3. `.env.example` lists every environment variable used anywhere, with placeholder values. Never commit real keys.
4. Compose works without .env: list every variable under `environment:` as `${VAR:-default}`. Treat empty values and values starting with "your_" as "not set".
5. Any feature that needs a key shows "key not set" in the UI and returns {"status":"key_not_set"} from the API. It must never crash or block the core flow.

STACK
- frontend: React + Vite + TypeScript + Tailwind, multi-stage Dockerfile, served by nginx, which proxies /api to the backend (one public port). Use proxy_buffering off on the SSE route.
- backend: Python 3.12 + FastAPI + uvicorn + SQLAlchemy.
- db: postgres:16-alpine with a named volume and healthcheck. Backend uses depends_on with condition service_healthy and also retries its DB connection. Seed data is idempotent. Add healthchecks to backend and frontend.
- Realtime: Server-Sent Events at /api/events.

ENVIRONMENT VARIABLES (.env.example, with a comment above each)
APP_PORT=8080, POSTGRES_USER=phc, POSTGRES_PASSWORD=change_me_dev_only, POSTGRES_DB=phc, DATABASE_URL=postgresql://phc:change_me_dev_only@db:5432/phc, DEFAULT_LANGUAGE=mr, TTS_RATE=0.85, STALE_STATUS_HOURS=24, ALLOW_BROWSER_STT=false, LLM_API_KEY=your_llm_api_key_here, LLM_MODEL=your_model_name_here, SARVAM_API_KEY=your_sarvam_api_key_here, TELEPHONY_PROVIDER=none, TELEPHONY_AUTH_TOKEN=your_telephony_auth_token_here.
The backend reads them through one settings module. A test checks that every variable it reads appears in .env.example.

BACKEND API
GET /api/health; GET /api/config (each feature "ok" or "key_not_set"); POST /api/session; POST /api/turn {session_id, text, language_hint, input_method} returns {reply_text, reply_lang, state, normalised_text, parsed_digits, end_call}; GET/POST/PATCH /api/samples; GET /api/call-logs; GET /api/impact; GET /api/events (SSE); POST /api/voice-note (needs SARVAM_API_KEY); POST /api/telephony/webhook {call_id, text} (needs TELEPHONY_AUTH_TOKEN, calls the same engine). The LLM fallback runs only if LLM_API_KEY is set.

CONVERSATION ENGINE (pure Python, no web or DB imports, with pytest tests)
1. Greet in all three languages; detect language from script and keywords.
2. Any utterance means "check my report". Ask for the 4-digit token.
3. Parse it, read the digits back slowly, ask yes or no.
4. Look up and reply: READY (counter hours, bring token); PROCESSING (date, don't travel today); SENT_TO_DISTRICT_LAB (date, don't travel yet); NOT FOUND (check slip or ask at counter).
5. Offer another check, or say goodbye. Log the outcome.
Sentences under 15 words, in simple spoken language. Use a translations object keyed by language, not if/else chains. Speak only status and timing, never test results. Store no names or phone numbers.

REAL-WORLD SPEECH (implement and test each)
- Noise: Flow may return nothing, fragments or garbage. After 8 seconds of nothing say "I can't hear you. Please move somewhere quieter and speak slowly." During token steps ignore text that isn't a number or yes/no and re-ask. After 3 failures offer the keypad, then say "Please ask at the PHC counter" and end.
- Accents and dialects (Varhadi, Ahirani, Konkani-influenced Marathi, Bhojpuri-influenced Hindi): accept variant digit spellings (paach/pach/panch, saha/chhe, nau/nav) in Devanagari or Roman script, with fuzzy matching at edit distance 1. Always read digits back; confirmation is the safety net.
- Mixed languages: normalise script and punctuation, match keywords language-agnostically, reply in the language the patient used last. "Mera token char paanch two one hai" must work.
- Misheard input: wrong digit count gets "I heard 3 digits. Please say all 4 slowly." "No" at confirmation asks again, one digit at a time. A correction like "no, second digit is 5" changes only that digit, then reconfirms. An unknown token asks once whether the digits were right before saying "not found". Never guess silently or give status for an unconfirmed token.
- Stale data: if a status was updated more than STALE_STATUS_HOURS ago, say "I'm not sure. Please check at the counter."

PARSER
Resolve to 4521: "4521.", "4,521", "4 5 2 1", "४५२१", "Four five two one.", "forty-five twenty-one", "चार पाच दोन एक", "char paanch do ek". "Double five" = 55. Strip punctuation and fillers ("um", "mhanje"). Accept "Yes.", "हो.", "नाही!", "sahi hai."

FRONTEND
- Patient screen ("/"): big green Start Call button, red End Call, timer, pulsing "Listening for Flow..." and "Speaking..." states in all three languages. One huge always-focused text area (28px+) receives Flow dictation. Send a turn on Enter or after 1500 ms without change, then clear and refocus. Dictating while the assistant speaks cancels its speech. Dismissible setup banner: open Flow, set its language, click the box, speak. Language chips and a large keypad are fallbacks. If no Marathi voice is installed, fall back to a Hindi voice and rely on captions. Collapsible judge panel shows sample tokens, engine state, and per turn the raw text, normalised text and parsed digits. Fonts 20px+, high contrast, mobile-first.
- Staff screen ("/staff"): sample table with Mark Ready, status dropdown and Add sample (auto 4-digit token); call log; impact counter (each "not ready" answer = one trip avoided = 3 hours, Rs 100). Updates arrive live over SSE.
- Status page ("/status"): badges for Database, Wispr Flow input (no key needed), Browser speech output, LLM fallback, Voice-note transcription and Phone line. Missing keys show "key not set" in grey, never red.

DATA
Sample: token, test_type, collected_date, status (READY | PROCESSING | SENT_TO_DISTRICT_LAB), expected_ready_date, counter_hours, updated_at. CallLog: timestamp, language, token, input_method, outcome. Seed 10 samples with dates relative to today, including 4521 READY, 4522 PROCESSING (tomorrow), 4524 SENT_TO_DISTRICT_LAB (3 days).

DELIVERABLES
README with run steps, a 2-minute demo script, key-not-set behaviour, limitations, how Sarvam AI/Bhashini and Twilio/Exotel plug in, and a "How Wispr Flow was used" section. In that section leave clearly marked TODO placeholders for my own notes; do not invent claims about how I used Flow. Also docs/ARCHITECTURE.md with a Mermaid diagram.

FINAL ACCEPTANCE (run all, then push)
1. Fresh clone, no .env: `docker compose up --build` shows the patient screen at localhost:8080 with no errors about missing keys.
2. /status shows database connected and three features "key not set".
3. Dictating "Majha blood test report aala ka?" then "4,521." confirms 4521 and says ready. "Four five two one." and "४५२१" behave the same.
4. "No." re-asks; a one-digit correction works; an unknown token and three silent turns end gracefully.
5. Token 4522 says not ready. Mark Ready on /staff, and the next call says ready with no page refresh.
6. pytest passes, including the .env.example completeness test.
7. check_secrets.sh passes, and `git ls-files` shows no .env.
8. Tag the final commit `v1.0-demo` and push it with `git push origin v1.0-demo`.