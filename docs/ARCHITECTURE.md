# Architecture

```mermaid
flowchart LR
  Patient[Patient browser] -->|Wispr types text| Frontend[React and Nginx]
  Staff[Staff browser] -->|REST| Frontend
  Frontend -->|/api| Backend[FastAPI]
  Frontend -->|SSE| Backend
  Backend --> Engine[Pure Python dialogue engine]
  Backend --> Parser[Speech parser]
  Backend --> DB[(PostgreSQL)]
  Backend -->|optional| Sarvam[Sarvam AI or Bhashini]
  Backend -->|optional| Phone[Twilio or Exotel]
  Browser[Browser speechSynthesis] --> Patient
```

The public port is 8080. Nginx proxies API and SSE traffic to the backend. PostgreSQL stores samples and call logs. The engine never imports web or database code.
