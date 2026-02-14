@echo off
echo ========================================
echo   Wingo App 24/7 Starter
echo ========================================
echo.

:: Create logs directory
if not exist "logs" mkdir logs

:: Check if PM2 is installed
where pm2 >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] PM2 not found. Installing globally...
    npm install -g pm2 pm2-windows-startup
    echo.
)

:: Build the React frontend for production
echo [1/4] Building React frontend...
cd neural-oracle
call npm install
call npm run build
cd ..
echo.

:: Start all services with PM2
echo [2/4] Starting services with PM2...
pm2 delete all 2>nul
pm2 start ecosystem.config.js
echo.

:: Set PM2 to start on Windows boot
echo [3/4] Setting up auto-start on Windows boot...
pm2 save
pm2-startup install
echo.

:: Show status
echo [4/4] Current status:
pm2 status
echo.

echo ========================================
echo   All services are now running 24/7!
echo ========================================
echo.
echo   API Server:  http://localhost:5000
echo   Frontend:    http://localhost:4173
echo.
echo   Useful PM2 commands:
echo     pm2 status    - Check status
echo     pm2 logs      - View logs
echo     pm2 restart all - Restart all
echo     pm2 stop all  - Stop all
echo ========================================
pause
