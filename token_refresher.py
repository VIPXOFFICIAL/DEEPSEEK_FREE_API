# Developer / Owner / Creator: @VIP_X_OFFICIAL
# #VIP_X_OFFICIAL #DeepSeek4Free

#!/usr/bin/env python3
"""
DeepSeek Token Auto-Refresher
- Checks every 10 minutes
- Method 1: Reads new_token.txt (user can drop fresh token anytime)
- Method 2: Tries to extract from browser localStorage (if profile is logged in)
- Updates .env and restarts deepseek-api only when token changes
"""

import os
import sys
import time
import json
import subprocess
import logging
from pathlib import Path
from datetime import datetime

import schedule

# ---------- Config ----------
BASE_DIR = Path("/root/deepseek4free")
ENV_FILE = BASE_DIR / ".env"
TOKEN_DROP_FILE = BASE_DIR / "new_token.txt"          # User can put fresh token here
LOG_FILE = BASE_DIR / "logs" / "token_refresher.log"
CHECK_INTERVAL_MINUTES = 10

# ---------- Logging ----------
LOG_FILE.parent.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("token_refresher")


def get_current_token():
    """Read current token from .env"""
    if not ENV_FILE.exists():
        return None
    for line in ENV_FILE.read_text().splitlines():
        if line.startswith("DEEPSEEK_AUTH_TOKEN="):
            return line.split("=", 1)[1].strip().strip("\"'")
    return None


def save_token(token: str) -> bool:
    """Write new token to .env"""
    token = token.strip().strip("\"'")
    if not token or len(token) < 20:
        log.warning("Token too short, ignoring")
        return False

    content = f"DEEPSEEK_AUTH_TOKEN={token}\n"
    ENV_FILE.write_text(content)
    log.info(f"Token saved to .env (length={len(token)})")
    return True


def restart_api_service() -> bool:
    """Restart the deepseek-api systemd service"""
    try:
        subprocess.run(["systemctl", "restart", "deepseek-api"], check=True, capture_output=True)
        time.sleep(2)
        result = subprocess.run(["systemctl", "is-active", "deepseek-api"], capture_output=True, text=True)
        if result.stdout.strip() == "active":
            log.info("deepseek-api service restarted successfully")
            return True
        else:
            log.error("Service restart failed - not active")
            return False
    except Exception as e:
        log.error(f"Failed to restart service: {e}")
        return False


def test_token(token: str) -> bool:
    """Quick test if token is accepted by DeepSeek"""
    try:
        from curl_cffi import requests
        headers = {
            "authorization": f"Bearer {token}",
            "content-type": "application/json",
            "origin": "https://chat.deepseek.com",
            "referer": "https://chat.deepseek.com/",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-app-version": "20241129.1",
            "x-client-locale": "en_US",
            "x-client-platform": "web",
            "x-client-version": "1.0.0-always",
        }
        resp = requests.post(
            "https://chat.deepseek.com/api/v0/chat_session/create",
            headers=headers,
            json={"character_id": None},
            impersonate="chrome120",
            timeout=15,
        )
        data = resp.json()
        if data.get("code") == 0:
            log.info("Token test: VALID")
            return True
        else:
            log.warning(f"Token test: INVALID → {data.get('msg')}")
            return False
    except Exception as e:
        log.error(f"Token test failed: {e}")
        return False


def check_drop_file():
    """Check if user dropped a new token in new_token.txt"""
    if not TOKEN_DROP_FILE.exists():
        return None
    try:
        content = TOKEN_DROP_FILE.read_text().strip()
        if not content:
            return None
        # Support both raw token and full JSON
        if content.startswith("{"):
            data = json.loads(content)
            token = data.get("value") or data.get("token")
        else:
            token = content

        if token and len(token) > 20:
            # Clear the file after reading
            TOKEN_DROP_FILE.write_text("")
            log.info("Found new token in new_token.txt")
            return token.strip()
    except Exception as e:
        log.error(f"Error reading drop file: {e}")
    return None


def try_browser_extract():
    """
    Attempt to extract token from a persistent browser profile.
    This only works if the profile is already logged in.
    """
    try:
        from DrissionPage import ChromiumPage, ChromiumOptions

        profile_dir = BASE_DIR / "browser_profile"
        profile_dir.mkdir(exist_ok=True)

        options = ChromiumOptions()
        options.set_argument("--no-sandbox")
        options.set_argument("--disable-gpu")
        options.set_argument("--headless=new")
        options.set_argument("--disable-dev-shm-usage")
        options.set_user_data_path(str(profile_dir))
        options.set_paths(browser_path="/usr/bin/google-chrome")

        page = ChromiumPage(addr_or_opts=options)
        try:
            page.get("https://chat.deepseek.com", timeout=20)
            time.sleep(4)

            # Extract userToken from localStorage
            result = page.run_js('return localStorage.getItem("userToken");')
            if result:
                try:
                    data = json.loads(result)
                    token = data.get("value")
                    if token:
                        log.info("Successfully extracted token from browser localStorage")
                        return token
                except Exception:
                    pass
            log.info("No valid userToken found in browser localStorage (profile may not be logged in)")
        finally:
            page.quit()
    except Exception as e:
        log.warning(f"Browser extract failed: {e}")
    return None


def refresh_job():
    """Main job that runs every 10 minutes"""
    log.info("=" * 50)
    log.info("Running token refresh check...")

    current = get_current_token()
    new_token = None

    # Priority 1: User dropped a token
    new_token = check_drop_file()

    # Priority 2: Try browser extraction
    if not new_token:
        new_token = try_browser_extract()

    if not new_token:
        log.info("No new token found. Keeping current one.")
        # Still test current token
        if current and not test_token(current):
            log.warning("⚠️  Current token is INVALID. Please drop a new token in new_token.txt")
        return

    if new_token == current:
        log.info("Token unchanged.")
        return

    # Validate before applying
    if not test_token(new_token):
        log.error("New token failed validation. Not applying.")
        return

    # Apply
    if save_token(new_token):
        restart_api_service()
        log.info("✅ Token updated and API restarted successfully")


def main():
    log.info("DeepSeek Token Auto-Refresher started")
    log.info(f"Check interval: every {CHECK_INTERVAL_MINUTES} minutes")
    log.info(f"Drop file: {TOKEN_DROP_FILE}")
    log.info("You can put a fresh token in new_token.txt anytime")

    # Run once at startup
    refresh_job()

    # Schedule
    schedule.every(CHECK_INTERVAL_MINUTES).minutes.do(refresh_job)

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
