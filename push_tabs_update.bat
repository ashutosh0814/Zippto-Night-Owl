@echo off
echo ==========================================
echo Pushing Tab-Based Dashboard to GitHub
echo ==========================================
echo.
echo This will push the new tabbed layout:
echo - Tab 1: 12 Key Insights
echo - Tab 2: City Performance
echo - Tab 3: Hourly Trends  
echo - Tab 4: A/B Experiment
echo - Tab 5: Data Quality
echo - Tab 6: Executive Summary
echo.
pause

cd /d "%~dp0"
git push origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ==========================================
    echo SUCCESS! Tabs dashboard pushed
    echo ==========================================
    echo.
    echo Wait 1-2 minutes for Streamlit to redeploy
    echo Dashboard will be at:
    echo https://zippto-night-owl-008.streamlit.app
    echo.
) else (
    echo.
    echo ==========================================
    echo Push failed - try GitHub Desktop
    echo ==========================================
    echo.
)

pause
