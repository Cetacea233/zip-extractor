@echo off
REM 打包脚本 - 使用 PyInstaller 生成 exe

echo ========================================
echo 开始打包...
echo ========================================

REM 安装依赖
pip install pyinstaller

REM 使用 PyInstaller 打包，将 7z.exe 作为数据文件打包进去
pyinstaller ^
    --onefile ^
    --name "图片提取工具" ^
    --console ^
    --clean ^
    --add-data "Lib/7z.exe;Lib" ^
    extractor.py

echo ========================================
echo 打包完成！
echo 可执行文件位于: dist\图片提取工具.exe
echo ========================================

pause
