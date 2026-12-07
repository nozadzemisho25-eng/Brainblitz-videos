# Brain Blitz weekly batch

## CURRENT STYLE: v5 "level" edition (Dec 5 2026) — use generator/quiz_v5.py
- Voice: ElevenLabs Adam (voice_id pNInz6obpgDQGcFmaJgB, model eleven_v4, generations_count 1) with emotion tags ([excited], [laughs], [surprised]...). The whole video is ONE speech call; word timings from the run status go into the quiz JSON under "el".
- Get the mp3 into the repo: dispatch .github/workflows/fetch-audio.yml (inputs url = ElevenLabs media url, path = voice/quizNNN.mp3), then pull. Dispatch ONE AT A TIME and wait for each to finish (GitHub cancels a second queued run).
- Simple timing form: el.segments = [[start,end] x7] from the word timings (first token start, last token end of each line).
- Every video is a LEVEL (level = video number). Hook pill on Q1 e.g. "90% fail #3". Voice opens "Level N. ..." and ends "Got all three? Subscribe. You're in the top ten percent. Level N+1 is harder."
- el.lines = 7 lines (q1, r1, q2, r2, q3, r3, end) whose tokens match the words list 1:1; prefix a token with ~ to cut it from the video.
- Render: `BB_TIMER=1.5 python3 generator/quiz_v5.py generator/quizzes/quiz027.json brainblitz_027_v5.mp4`
- Dec 7 2026: viewers said quizzes were too easy. Q1 medium, Q2 harder, Q3 a brutal trick/'wait, really?' question. Set "like": true in the JSON -> blue 'GOT IT? HIT LIKE' pill on the Q3 reveal; r3 voice line ends 'Got it? Hit like.' Render with BB_TIMER=1.6, speed 1.15. Fetch audio via REST: generator/../work fetch = POST repos/.../actions/workflows/fetch-audio.yml/dispatches (gh GraphQL is blocked).
- Free ElevenLabs = 10k credits/month, about 420 per video. Keep scripts tight (target ~22-25s video).

---

## CURRENT STYLE: v3 "creator" edition (Dec 2026) — use generator/quiz_v3.py
COLOURS: keep the bright purple->magenta gradient + yellow answer pills (owner asked for colour back, Dec 4 2026 — no dark backgrounds). Output names use _v4.mp4.
Why: v2 looked like a Canva template + robotic voice. v3 = question on screen at frame 0,
hook as a small pill (no STOP SCROLLING banner), word-by-word captions, timer bar + ticks (no drumroll/3-2-1 voice),
casual spoken lines, Kokoro voice am_michael (am_adam is Kokoro's lowest-graded voice) with room tone, quiet lo-fi bed,
no emoji spam, no fake subscribe animation. Target 23-26s.
Render: `TTS_DIR=generator/tts python3 generator/quiz_v3.py generator/quizzes/quiz017.json brainblitz_027_v4.mp4`
v3 JSON: {"seed", "hook", "questions": [{"q", "say" (spoken, Q1 includes the hook), "options"[3], "answer", "reveal" (spoken + caption, casual, numbers as words)}]}
Q1 easy, Q2 medium, Q3 surprising "wait, really?" fact that drives comments. Vary the Buffer caption per video.

---
(legacy v2 notes below)

Channel: BrainBlitzz (YouTube), posted via Buffer. Faceless 3-question quiz Shorts, ~25s, Adam voice (Kokoro am_adam), lo-fi music.

## Render
```
pip install --break-system-packages -q kokoro-onnx soundfile numpy pillow
mkdir -p generator/tts && cd generator/tts
curl -sL -o kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sL -o voices-v1.0.bin  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd ../.. && TTS_DIR=generator/tts python3 generator/quiz.py generator/quizzes/quiz008.json brainblitz_008.mp4
```
Needs ffmpeg and the Poppins-Bold font at /usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf.

## Style (v2, funny edition) — required
Videos must be fun, not a dry quiz. Each video: "STOP SCROLLING" hook, Adam voice on everything,
drumroll countdown, a funny voiced ROAST at every reveal, reaction emoji, subscribe nudge, subscribe ending.

## Quiz JSON
`{"hook": "Only 1% get all 3 right", "hook_voice": "Stop scrolling! Only one percent of people get all three right.", "seed": N, "questions": [{"q": "...", "options": ["A","B","C"], "answer": 0-2, "roast": "Cheetah! A horse wouldn't even see it leave.", "emoji": "🐆"}]}`
- roast: starts with the answer, then ONE short cheeky joke (under ~12 words after the answer), friendly teasing, never mean about groups of people. Write numbers as words in roasts so the voice reads them well.
- emoji: one single-codepoint emoji that fits the joke (avoid flags and ZWJ combos).
- 3 questions, 3 options each, short options (fit one pill), questions under ~45 chars.
- Only well-established facts; no disputed answers. Never reuse a question in questions_used.txt (append new ones).
- Vary the correct answer position and the hook.
- Don't commit generator/tts/ (model files).

## Post
Video URL: https://raw.githubusercontent.com/nozadzemisho25-eng/Brainblitz-videos/main/<file>.mp4
Buffer YouTube channel id 6b08778e8541f09ecbb38d6a. metadata.youtube: type short, categoryId "24", madeForKids false, privacy public. 19:00 Asia/Tbilisi (+04:00) daily.
Description: Can you beat the timer? ⚡ Comment your score 👇 New brain teasers every day. #quiz #trivia #brainteaser #shorts
Buffer free plan: max 10 scheduled posts at once.
