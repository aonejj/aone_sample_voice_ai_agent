# Voice AI Agent

A real-time voice conversation AI agent web application.

---

## Tech Stack

**Server**
- Python 3.11, FastAPI, uvicorn
- Silero VAD — Voice Activity Detection
- faster-whisper (base) — Speech-to-Text (STT)
- Ollama (qwen2.5:1.5b) — LLM inference
- kokoro-onnx — Text-to-Speech (TTS)
- SQLite — User authentication and conversation history

**Client**
- TypeScript, Web Audio API, AudioWorklet
- WebSocket — binary PCM streaming + text control messages over a single connection

---

## Implementation Scope

- [x] Real-time voice conversation pipeline (VAD → STT → LLM → TTS)
- [x] Visual turn indicator (user speaking / ai speaking)
- [x] Real-time conversation log display
- [x] User authentication (sign-up / login / token-based session)
- [x] Conversation history storage and retrieval (SQLite)
- [x] LLM model selection UI
- [x] Multiple concurrent users (independent session management)

---

## Limitations & Known Issues

**No Korean TTS Support**
Several local Korean TTS models were evaluated, but none met acceptable quality standards. The current implementation uses English TTS (kokoro-onnx). Korean STT via faster-whisper works correctly.

**Development Environment Constraints**
Developed on VM Ubuntu with CPU-only inference. VAD, STT, LLM, and TTS all run on CPU. In a production environment with GPU acceleration, response latency would be significantly reduced.

**Multi-session Not Verified**
`SessionManager` is designed to manage independent sessions per user_id, with each WebSocket receive loop running independently. However, since STT (faster-whisper) and TTS (kokoro-onnx) are CPU-intensive operations, simultaneous requests from multiple users may cause interference and increased latency. Multi-session testing was not performed due to VM resource constraints. This would be largely mitigated in a GPU environment.

**Not Implemented**
- Interrupt / barge-in (user interrupting AI mid-speech)
- Conversation history pagination
- HTTPS / WSS

---

## Design Highlights

**Echo Loopback Prevention**
TTS audio played through the speaker can be re-captured by the microphone and re-detected by VAD, causing an infinite loop. This is handled via a server-side flag (`is_user_speaking`). Incoming PCM is dropped during AI speech, and the turn is handed back only after TTS playback completes.

**PCM Pacing**
A `pcmPacer` module controls chunk-level flow to prevent buffer underrun caused by the speed difference between TTS synthesis and WebSocket transmission.

**Pre-roll Buffer**
Approximately 200ms of audio prior to speech onset is retained to prevent the first syllable from being clipped due to VAD detection delay.

**Binary/Text Mixed WebSocket Protocol**
PCM audio is transmitted as binary frames, while control messages (turn signaling, authentication, conversation history) are sent as text frames — all over a single WebSocket connection.

---

## Folder Structure

```
sample_voice_ai_agent/
├── client/
│   ├── src/
│   │   ├── main.ts
│   │   ├── voiceClient.ts
│   │   ├── webSocket.ts
│   │   ├── audioPlayer.ts
│   │   ├── audioCapturer.ts
│   │   └── pcmProcessor.js
│   ├── index.html
│   ├── tsconfig.json
│   └── package.json
└── server/
    └── src/
        ├── main.py
        ├── ws.py
        ├── auth.py
        ├── session.py
        ├── sessionManager.py
        ├── pcmPacer.py
        ├── resampler.py
        ├── voiceActiveDetector.py
        ├── sttWhisper.py
        ├── llmOllama.py
        └── ttsKokoro.py
```

---

## Installation & Setup

### Client

```bash
cd client
npm init -y
npm install typescript --save-dev
npm run build
npx serve .
```

Open `http://localhost:3000` in your browser.

---

### Server

#### 1. Python 3.11 Virtual Environment

```bash
cd server
~/.pyenv/versions/3.11.9/bin/python -m venv venv
source venv/bin/activate
```

#### 2. Core Packages

```bash
pip install uvicorn[standard] fastapi numpy scipy
```

#### 3. PyTorch (CPU) + Silero VAD

```bash
pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install --no-cache-dir silero-vad
```

#### 4. faster-whisper + Model Download

```bash
pip install --no-cache-dir faster-whisper
pip install "huggingface_hub[cli]"
huggingface-cli download Systran/faster-whisper-base --local-dir ./whisper_model_base
```

#### 5. Ollama

```bash
sudo apt-get install -y zstd
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:1.5b
pip install ollama
```

#### 6. kokoro-onnx TTS

```bash
pip install kokoro-onnx
wget https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
wget https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

#### 7. Run the Server

```bash
cd server
source venv/bin/activate
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

---

## Usage

1. Start the server (`localhost:8000`)
2. Start the client (`localhost:3000`)
3. Sign up and log in via the browser
4. Click `Agent Connect` (engine initialization takes ~10–30 seconds)
5. Once status shows `user speaking`, speak into your microphone
6. The turn switches automatically after the AI responds

---

## Future Considerations

- Migrate to WebRTC for ultra-low latency and built-in browser AEC/NS
- Apply Whisper large-v3 and a high-quality Korean TTS model in a GPU environment
- Maintain LLM conversation history context (currently single-turn queries)
- Implement interrupt / barge-in
- Dockerize the application
- Apply HTTPS / WSS
