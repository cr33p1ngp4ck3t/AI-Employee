// PM2 Process Management for AI Employee
// Start all: pm2 start ecosystem.config.js
// Monitor: pm2 monit
// Logs: pm2 logs

module.exports = {
  apps: [
    {
      name: "orchestrator",
      script: "orchestrator/orchestrator.py",
      interpreter: "watchers/.venv/Scripts/python.exe",
      cwd: __dirname,
      args: "--dry-run",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
    },
    {
      name: "gmail-watcher",
      script: "watchers/gmail_watcher.py",
      interpreter: "watchers/.venv/Scripts/python.exe",
      cwd: __dirname,
      args: "--vault-path ./vault --credentials ./watchers/credentials.json",
      restart_delay: 10000,
      max_restarts: 10,
      autorestart: true,
    },
    {
      name: "file-watcher",
      script: "watchers/filesystem_watcher.py",
      interpreter: "watchers/.venv/Scripts/python.exe",
      cwd: __dirname,
      args: "--vault-path ./vault",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
    },
    {
      name: "whatsapp-watcher",
      script: "watchers/whatsapp_watcher.py",
      interpreter: "watchers/.venv/Scripts/python.exe",
      cwd: __dirname,
      args: "--vault-path ./vault --session ./whatsapp_session",
      restart_delay: 10000,
      max_restarts: 5,
      autorestart: true,
      // WhatsApp needs visible browser — don't start by default
      env: { HEADLESS: "false" },
    },
    {
      name: "finance-watcher",
      script: "watchers/finance_watcher.py",
      interpreter: "watchers/.venv/Scripts/python.exe",
      cwd: __dirname,
      args: "--vault-path ./vault",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
    },
  ],
};
