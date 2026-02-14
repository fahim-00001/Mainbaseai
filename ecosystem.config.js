/**
 * PM2 Ecosystem Configuration
 * Run: pm2 start ecosystem.config.js
 * 
 * This will keep both the API server and React frontend running 24/7
 * with automatic restarts on crashes or system reboots.
 */

module.exports = {
  apps: [
    {
      name: 'wingo-api',
      script: 'wingo_api_server.py',
      interpreter: 'python',
      cwd: __dirname,
      watch: false,
      autorestart: true,
      max_restarts: 10,
      restart_delay: 5000,
      env: {
        FLASK_ENV: 'production'
      },
      // Logging
      error_file: './logs/api-error.log',
      out_file: './logs/api-out.log',
      log_date_format: 'YYYY-MM-DD HH:mm:ss',
      merge_logs: true
    },
    {
      name: 'neural-oracle',
      script: 'npm',
      args: 'run preview -- --host 0.0.0.0 --port 4173',
      cwd: './neural-oracle',
      watch: false,
      autorestart: true,
      max_restarts: 10,
      restart_delay: 5000,
      // Logging
      error_file: './logs/frontend-error.log',
      out_file: './logs/frontend-out.log',
      log_date_format: 'YYYY-MM-DD HH:mm:ss',
      merge_logs: true
    }
  ]
};
