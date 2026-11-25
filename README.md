# DeepSeek4Free API

**Developer / Owner / Creator:** [@VIP_X_OFFICIAL](https://t.me/VIP_X_OFFICIAL)

Free & OpenAI-compatible HTTP API for DeepSeek (V3 / R1) using reverse-engineered private API.

---

## ✨ Features

- 🔄 OpenAI-compatible `/v1/chat/completions` endpoint
- 📡 Streaming + Non-streaming support
- 🧠 Thinking / Reasoner mode support
- 🔁 Smart Chat Session Reuse (reduces ban risk)
- 🔑 Token Auto-Refresh system
- 🛡️ Cloudflare bypass support
- ⚡ FastAPI powered

---

## 🚀 Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/deepseek4free.git
cd deepseek4free
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install fastapi uvicorn python-dotenv schedule
```

Then follow **SETUP.md** for full configuration.

---

## 📡 API Usage

**Base URL:** `http://YOUR_SERVER_IP:8001`

### Health
```bash
curl http://localhost:8001/health
```

### Chat Completion
```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-chat",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": false
  }'
```

### Streaming
```bash
curl -N -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-chat",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

---

## 📁 Project Structure

```
deepseek4free/
├── api_server.py          # Main OpenAI-compatible API
├── token_refresher.py     # Auto token refresh (every 10 min)
├── update_token.sh        # Quick token updater
├── example.py             # CLI example
├── dsk/                   # Core DeepSeek library
├── requirements.txt
├── SETUP.md
└── README.md
```

---

## 👤 Credits

**Developer, Owner & Creator:**  
**@VIP_X_OFFICIAL**

All rights reserved by @VIP_X_OFFICIAL

---

## 📜 License

This project is licensed under the **VIP_X_OFFICIAL License**.  
See the [LICENSE](LICENSE) file for details.

---

Made with ❤️ by **@VIP_X_OFFICIAL**
