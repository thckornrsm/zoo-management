@echo off
setlocal
pushd "%~dp0" || exit /b 1
"..\odoo\.venv311\Scripts\python.exe" "..\odoo\odoo-bin" -c "..\odoo\odoo.conf" -d zoo_db -u changan_zoo
set "ZOO_EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %ZOO_EXIT_CODE%
