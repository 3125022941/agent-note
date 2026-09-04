@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在编译 16_base16.cpp + 16多文件编译与函数.cpp ...
g++ -fexec-charset=GBK -g 16_base16.cpp 16多文件编译与函数.cpp -o app.exe
if errorlevel 1 (
    echo 编译失败，请查看上方错误信息。
    pause
    exit /b 1
)
echo 编译成功，运行结果：
app.exe
pause
