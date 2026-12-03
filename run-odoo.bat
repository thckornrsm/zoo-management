@echo off
setlocal
pushd "%~dp0" || exit /b 1
"..\odoo\.venv311\Scripts\python.exe" "%~dp0scripts\run_odoo.py" -c "..\odoo\odoo.conf" -d zoo_db
set "ZOO_EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %ZOO_EXIT_CODE%
