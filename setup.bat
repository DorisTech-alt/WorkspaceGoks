@echo off
cd /d %~dp0
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen2.5:1.5b
ollama pull qwen2.5-coder:1.5b
ollama pull moondream
echo.
echo Setup done. Run start.bat
pause
