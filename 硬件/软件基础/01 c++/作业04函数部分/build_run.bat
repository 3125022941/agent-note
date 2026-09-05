@echo off
rem build & run homework 04 (cache.cpp + main.cpp)
cd /d "%~dp0"
echo Compiling cache.cpp + main.cpp ...
g++ -fexec-charset=GBK -g cache.cpp main.cpp -o app.exe
if errorlevel 1 (
    echo Build FAILED. Please check errors above.
    pause
    exit /b 1
)
echo Build OK. Running app.exe:
app.exe
pause
