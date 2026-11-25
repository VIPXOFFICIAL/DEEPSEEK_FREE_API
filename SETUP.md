# SETUP.md - Full Setup Guide

**Developer / Owner / Creator:** @VIP_X_OFFICIAL

---

## Requirements

- Ubuntu 22.04 / 24.04 (or any modern Linux)
- Python 3.10+
- Root or sudo access
- Google Chrome (for Cloudflare bypass & token tools)

---

## 1. Install System Dependencies

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git wget curl
```

### Install Google Chrome (required)

```bash
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install -y ./google-chrome-stable_current_amd64.deb
```

---

## 2. Clone & Setup Project

```bash
git clone https://github.com/YOUR_USERNAME/deepseek4free.git
cd deepseek4free

python3 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
pip install fastapi uvicorn python-dotenv schedule python-multipart
```

---

## 3. Get DeepSeek Auth Token

1. Open https://chat.deepseek.com and login
2. Press `F12` → **Application** tab → **Local Storage** → `https://chat.deepseek.com`
3. Find key `userToken`
4. Copy the **value** field

Create `.env` file:

```bash
echo "DEEPSEEK_AUTH_TOKEN=YOUR_TOKEN_HERE" > .env
```

---

## 4. Run the API

```bash
source .venv/bin/activate
python api_server.py
```

API will start on: `http://0.0.0.0:8001`

---

## 5. (Recommended) Run as Systemd Service

```bash
sudo nano /etc/systemd/system/deepseek-api.service
```

Paste:

```ini
[Unit]
Description=DeepSeek4Free API by @VIP_X_OFFICIAL
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/deepseek4free
Environment="PATH=/root/deepseek4free/.venv/bin"
ExecStart=/root/deepseek4free/.venv/bin/python /root/deepseek4free/api_server.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable deepseek-api
sudo systemctl start deepseek-api
```

---

## 6. Token Auto Refresh (Optional but Recommended)

```bash
sudo nano /etc/systemd/system/deepseek-token-refresher.service
```

```ini
[Unit]
Description=DeepSeek Token Refresher by @VIP_X_OFFICIAL
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/deepseek4free
Environment="PATH=/root/deepseek4free/.venv/bin"
ExecStart=/root/deepseek4free/.venv/bin/python /root/deepseek4free/token_refresher.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable deepseek-token-refresher
sudo systemctl start deepseek-token-refresher
```

### How to update token later

```bash
./update_token.sh "YOUR_NEW_TOKEN"
```

Or just put token in `new_token.txt`

---

## 7. Test

```bash
curl http://localhost:8001/health

curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-chat","messages":[{"role":"user","content":"Hello"}],"stream":false}'
```

---

## Notes

- Tokens expire frequently. Use the token refresher.
- Session reuse is enabled by default (max 40 requests / 45 min per chat).
- Created by **@VIP_X_OFFICIAL**

---

**© @VIP_X_OFFICIAL - All Rights Reserved**
