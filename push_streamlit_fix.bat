@echo off
echo ======================================
echo Pushing Streamlit Fix to GitHub
echo ======================================
echo.
echo This will push the upgrade to streamlit>=1.40.0
echo and force Python 3.12 (instead of 3.14)
echo.
pause

cd /d "%~dp0"
git push origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ======================================
    echo SUCCESS! Code pushed to GitHub
    echo ======================================
    echo.
    echo Next steps:
    echo 1. Go to https://share.streamlit.io/
    echo 2. Find "Zippto-Night-Owl" app
    echo 3. Click the menu and "Reboot app"
    echo 4. Wait 2-3 minutes for deployment
    echo.
    echo Your dashboard will be live at:
    echo https://zippto-night-owl-008.streamlit.app
    echo.
) else (
    echo.
    echo ======================================
    echo ERROR: Push failed
    echo ======================================
    echo.
    echo Try using GitHub Desktop instead:
    echo 1. Open GitHub Desktop
    echo 2. You'll see 1 uncommitted change
    echo 3. Click "Push origin"
    echo.
)

pause
