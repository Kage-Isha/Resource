@echo off
echo ========================================
echo   Database Setup Script
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate

echo [1/3] Creating migrations...
python manage.py makemigrations

echo.
echo [2/3] Applying migrations...
python manage.py migrate

echo.
echo [3/3] Creating superuser...
echo.
echo Please enter superuser details:
python manage.py createsuperuser

echo.
echo ========================================
echo   Database Setup Complete!
echo ========================================
echo.
echo You can now start the servers with:
echo   cd ..
echo   START_SERVERS.bat
echo.
pause
