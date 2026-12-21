# Demo script (7 minutes)

Before the demo: `docker compose up --build`, two browser windows (one normal, one private).

| Time | Step | Expected result |
|------|------|-----------------|
| 0:00 | Guest opens /courses, chooses the tag `python`, then level "beginner" | the list narrows, each card shows lessons and total duration |
| 0:40 | Guest opens /courses/modern-frontend/lessons/1 | redirect to /login?next=… |
| 1:00 | /register with a new e-mail and a 15+ character password | signed in, lands on the page from `next` |
| 1:30 | /courses/modern-frontend → "Enroll" | the button becomes "Cancel enrollment", the counter grows, "online" status |
| 2:00 | Second window: sign in as akbota@example.com, open the same course, press "Like" | the first window shows the new number of likes without a reload |
| 2:40 | First window: "Start" → lesson 1, move the video to the middle, tick "Completed" | the video seeks; the progress bar on the course page shows 25% |
| 3:30 | /my-courses | the course with the progress bar and "Continue", "Cancel enrollment" asks for confirmation |
| 4:00 | Sign in as admin@example.com → /admin/courses → "Lessons" of a course → new lesson with a video file | "Lesson saved with the video", the lesson appears for students |
| 4:40 | Upload a .txt renamed to .mp4 | "Only MP4 and WebM files are accepted" (415), the lesson stays a draft |
| 5:10 | /assistant: recommendations for "I like data and python", a question, a search | links to courses; `mode: mock` |
| 5:50 | Course page: "Add to favorites", "Similar courses"; /favorites | the course is in favorites; similar courses are links |
| 6:30 | Terminal: `python check_all.py` | `141 of 141 as expected` |

## Search queries

In `AI_MODE=live` (OpenAI embeddings) these find a course without matching words:

1. "run my app in isolated boxes on a server" → DevOps with Docker
2. "keep hackers out of user accounts" → Web Security Essentials
3. "teach a computer to predict prices" → Machine Learning Fundamentals

The catalog cannot answer: "Where can I learn about the weather on Mars?" → "There are no suitable
courses in the catalog", empty sources.

In mock mode search matches words: "containers and docker" → DevOps with Docker.

## Fallback

If the network or OpenAI fails, switch to `AI_MODE=mock` (works offline) and show the screenshots in
`docs/screenshots/`.
