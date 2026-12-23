# Setup (about 20 minutes, free)
1. Telegram: message @BotFather, send /newbot, copy the token. Send your new bot "hi", then open
   https://api.telegram.org/bot<TOKEN>/getUpdates and copy the number at "chat":{"id":...}.
2. GitHub: create a public repository. Upload index.html, data.js and monitor.py.
   Then Add file > Create new file, name it .github/workflows/monitor.yml and paste that file's text.
3. Settings > Secrets and variables > Actions: add TG_TOKEN and TG_CHAT. Never put the token in a file.
4. Actions tab > monitor > Run workflow. You should get a Telegram message.
5. Settings > Pages > Deploy from branch > main. Your dashboard link appears there.
