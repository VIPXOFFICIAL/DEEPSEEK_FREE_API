#!/bin/bash
# Developer / Owner / Creator: @VIP_X_OFFICIAL
# #VIP_X_OFFICIAL #DeepSeek4Free

#!/bin/bash
# Quick token updater
# Usage: ./update_token.sh "YOUR_NEW_TOKEN"
#    or: echo "TOKEN" > new_token.txt && systemctl restart deepseek-token-refresher

TOKEN="$1"
if [ -z "$TOKEN" ]; then
  echo "Usage: $0 \"your_new_token_here\""
  echo "Or put token in new_token.txt"
  exit 1
fi

echo "$TOKEN" > /root/deepseek4free/new_token.txt
echo "Token written to new_token.txt"
systemctl restart deepseek-token-refresher
echo "Refresher restarted - it will pick up the token in a few seconds"
sleep 4
journalctl -u deepseek-token-refresher -n 15 --no-pager
