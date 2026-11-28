# Brain Blitz weekly batch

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
