# Use of AI assistants

- **Code.** An AI assistant (Claude) helped draft parts of the backend (video upload and Range
  delivery, the WebSocket channel, the AI module), the frontend pages and the Docker and CI files.
  Every change was run locally and checked with `check_all.py` and in the browser.
- **Checks.** The assistant suggested negative scenarios for `check_all.py` (413, 415, 416, 1008,
  4429, 429); we kept those that match the specification.
- **Documents.** The assistant helped with the first drafts of these documents; the decisions and
  numbers in them were checked by the team (for example, the search threshold was measured).
- **Inside the product.** The application itself uses the OpenAI API in `AI_MODE=live`
  (recommendations, search by meaning, answers from the catalog); see AI-01–AI-07 in ARCHITECTURE.md.

Each member read the code of their part and can explain it without the assistant.
