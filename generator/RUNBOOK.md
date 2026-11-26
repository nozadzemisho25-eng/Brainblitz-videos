# Brain Blitz weekly batch

Channel: BrainBlitzz (YouTube), posted via Buffer. Faceless 3-question quiz Shorts, ~25s, Adam voice (Kokoro am_adam), lo-fi music.

## Render
```
pip install --break-system-packages -q kokoro-onnx soundfile numpy pillow
mkdir -p generator/tts && cd generator/tts
curl -sL -o kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sL -o voices-v1.0.bin  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd ../.. && python3 generator/quiz.py generator/quizzes/quiz008.json brainblitz_008.mp4
```
Needs ffmpeg and the Poppins-Bold font at /usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf.

## Quiz JSON
`{"hook": "...", "cta": "Comment your score!", "seed": N, "questions": [{"q": "...", "options": ["A","B","C"], "answer": 0-2, "fact": "short line"}]}`
- 3 questions, 3 options each, short options (fit one pill), questions under ~45 chars.
- Only well-established facts; no disputed answers. Never reuse a question in questions_used.txt (append new ones).
- Vary the correct answer position and the hook.
- Don't commit generator/tts/ (model files).

## Post
Video URL: https://raw.githubusercontent.com/nozadzemisho25-eng/Brainblitz-videos/main/<file>.mp4
Buffer YouTube channel id 6b08778e8541f09ecbb38d6a. metadata.youtube: type short, categoryId "24", madeForKids false, privacy public. 19:00 Asia/Tbilisi (+04:00) daily.
Description: Can you beat the timer? ⚡ Comment your score 👇 New brain teasers every day. #quiz #trivia #brainteaser #shorts
Buffer free plan: max 10 scheduled posts at once.
