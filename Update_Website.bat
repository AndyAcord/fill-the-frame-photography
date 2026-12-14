@echo off
setlocal enabledelayedexpansion

:: Add Python, Node, and Git paths to session PATH if not already present
set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Git.MinGit_Microsoft.Winget.Source_8wekyb3d8bbwe\cmd;%LOCALAPPDATA%\Programs\Python\Python311;%LOCALAPPDATA%\Programs\Python\Python311\Scripts;%LOCALAPPDATA%\Programs\Nodejs;C:\Program Files\Git\cmd;%PATH%"

echo ========================================================
echo   Fill The Frame Photography - Update, Build ^& Deploy
echo ========================================================
echo.

:: Step 1: Promote any reviewed staged photos (if present) and sync photos/photos.json
echo [1/5] Promoting reviewed staged photos and synchronizing WebP renditions...
if exist dropbox_staging (
    python match_dropbox_local.py --promote-staging
    if %ERRORLEVEL% NEQ 0 (
        echo.
        echo [ERROR] Promoting staged photos failed. Please check the error above.
        pause
        exit /b %ERRORLEVEL%
    )
)
python sync_photos.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Photo synchronization failed. Please check the error above.
    pause
    exit /b %ERRORLEVEL%
)

:: Step 2: Build static export for Cloudflare Pages (cleaning stale cache first)
echo.
echo [2/5] Compiling static site export to ./out/...
if exist .next (
    rmdir /s /q .next 2>nul
)
call npm run build
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Site build failed. Please check the error above.
    pause
    exit /b %ERRORLEVEL%
)

:: Clean unoptimized raw camera source files from ./out/photos so only optimized WebP assets are deployed (staying well under Cloudflare's 25 MB limit)
echo Cleaning raw camera source images from ./out/photos...
powershell -NoProfile -Command "Get-ChildItem -Path 'out\photos' -Include '*.jpg', '*.jpeg', '*.png', '*.tif', '*.tiff', '*.cr2', '*.nef', '*.arw', '*.dng', '*.raw' -Recurse -ErrorAction SilentlyContinue | Remove-Item -Force" 2>nul

:: Step 3: Deploy ./out/ directly to Cloudflare Pages
echo.
echo [3/5] Deploying ./out/ to Cloudflare Pages...
call npx wrangler pages deploy out --project-name=fill-the-frame-photography
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [WARNING] Cloudflare Pages deploy returned an error code.
    echo If login is needed, run: npx wrangler login
)

:: Step 4: Stage public assets and src/data/photos.json
echo.
echo [4/5] Staging photo assets and metadata for Git...
git add -A public/ src/data/photos.json
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Git add failed.
    pause
    exit /b %ERRORLEVEL%
)

:: Also stage core repository files and scripts if modified
git add -A src/ .gitignore next.config.mjs Update_Website.bat sync_photos.py match_dropbox_local.py package.json package-lock.json README.md

:: Step 5: Commit with timestamped message and push to GitHub
echo.
echo [5/5] Committing and pushing to GitHub...

:: Generate formatted timestamp
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set "DT=%%I"
if not defined DT (
    set "COMMIT_TIME=%DATE% %TIME%"
) else (
    set "YYYY=!DT:~0,4!"
    set "MM=!DT:~4,2!"
    set "DD=!DT:~6,2!"
    set "HH=!DT:~8,2!"
    set "MIN=!DT:~10,2!"
    set "SEC=!DT:~12,2!"
    set "COMMIT_TIME=!YYYY!-!MM!-!DD! !HH!:!MIN!:!SEC!"
)

git diff-index --quiet HEAD --
if %ERRORLEVEL% NEQ 0 (
    git commit -m "Update portfolio photos and metadata - !COMMIT_TIME!"
    if %ERRORLEVEL% NEQ 0 (
        echo [WARNING] Git commit returned an error or nothing to commit.
    )
) else (
    echo No new changes to commit.
)

:: Push to remote
echo Pushing changes to GitHub (git push)...
git push origin main
if %ERRORLEVEL% NEQ 0 (
    git push
    if %ERRORLEVEL% NEQ 0 (
        echo.
        echo [NOTE] If you have not connected your GitHub remote yet, run:
        echo   git remote add origin https://github.com/AndyAcord/fill-the-frame-photography.git
        echo   git push -u origin main
    )
)

echo.
echo ========================================================
echo   Website update, build, Cloudflare deploy ^& Git sync complete!
echo ========================================================
echo.
pause
