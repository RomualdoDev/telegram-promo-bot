@echo off
chcp 65001 >nul
title Monitor de promocoes
rem Vai para a pasta deste arquivo, mesmo se for aberto por um atalho
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [erro] Ambiente virtual nao encontrado em .venv
    echo Rode a instalacao do README primeiro.
    pause
    exit /b 1
)

if not exist ".env" (
    echo [erro] Arquivo .env nao encontrado. Copie o .env.example e preencha.
    pause
    exit /b 1
)

echo Iniciando o monitor... feche esta janela para parar.
echo.
".venv\Scripts\python.exe" main.py

echo.
echo O monitor parou.
pause
