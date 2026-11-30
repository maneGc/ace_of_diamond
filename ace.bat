@echo off
rem ace.bat - corre todo el proyecto: compila, muestra el talento del jugador y abre la grafica.
rem Uso:  ace.bat                         te pregunta el jugador y la temporada
rem       ace.bat "Barry Bonds" 2001
rem       doble clic en el archivo tambien funciona.
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto sinpython

%PY% ace.py %*
goto fin

:sinpython
echo No encontre Python. Instalalo desde python.org (marca "Add python.exe to PATH") y vuelve a abrir este archivo.

:fin
rem deja la ventana abierta para leer el resultado (con doble clic se cerraria sola)
pause
endlocal
