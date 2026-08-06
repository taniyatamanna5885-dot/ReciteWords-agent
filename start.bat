@echo off
chcp 65001 >nul
title EngLearn 背单词 Agent
cd /d "%~dp0"

echo ========================================
echo   EngLearn 背单词 Agent - 一键启动
echo ========================================
echo.

REM ===== 1. 读取 .env 中的 API Key =====
if exist .env (
    for /f "usebackq delims=" %%a in (.env) do (
        echo %%a | findstr /b "LLM_API_KEY" >nul && set %%a
    )
) else (
    echo [错误] 缺少 .env 文件，请先创建并在其中填写 LLM_API_KEY
    echo 格式: LLM_API_KEY=sk-xxxx
    pause
    exit /b 1
)

if "%LLM_API_KEY%"=="" (
    echo [错误] .env 中未填写 LLM_API_KEY，请检查 .env 文件
    pause
    exit /b 1
)
echo [OK] API Key 已加载

REM ===== 2. 检查依赖是否安装 =====
cd /d "%~dp0backend"
python -c "import fastapi, uvicorn, litellm, yaml, aiosqlite, python_multipart" 2>nul
if errorlevel 1 (
    echo [提示] 后端依赖未安装，正在安装...
    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
)
cd /d "%~dp0"

if not exist "%~dp0frontend\node_modules" (
    echo [提示] 前端依赖未安装，正在安装...
    cd /d "%~dp0frontend"
    call npm install
    cd /d "%~dp0"
)

REM ===== 3. 清理残留端口进程（防止端口冲突） =====
echo.
echo [1/4] 检查端口占用...
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8001 " ^| findstr "LISTENING"') do (
    taskkill /f /pid %%p >nul 2>&1 && echo [OK] 已清理占用 8001 端口的旧进程
)
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    taskkill /f /pid %%p >nul 2>&1 && echo [OK] 已清理占用 8000 端口的旧进程
)

REM ===== 4. 启动后端 =====
echo.
echo [2/4] 启动后端 (127.0.0.1:8001)...
cd /d "%~dp0backend"
start "EngLearn-Backend" cmd /k "python -m uvicorn main:app --host 127.0.0.1 --port 8001"
cd /d "%~dp0"

REM ===== 5. 启动前端 =====
echo [3/4] 启动前端 (localhost:5173)...
cd /d "%~dp0frontend"
start "EngLearn-Frontend" cmd /k "npm run dev"
cd /d "%~dp0"

REM ===== 6. 等待服务就绪并打开浏览器 =====
echo [4/4] 等待服务启动...
timeout /t 6 /nobreak >nul
start http://localhost:5173

echo.
echo ========================================
echo   项目已启动！浏览器已自动打开
echo   关闭两个命令行窗口即可停止服务
echo   下次使用直接双击 start.bat
echo ========================================
timeout /t 3 /nobreak >nul
exit
