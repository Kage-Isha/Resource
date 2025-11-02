@echo off
echo Deleting old database and migration files...

REM Delete SQLite database
if exist "db.sqlite3" (
    del "db.sqlite3"
    echo Deleted: db.sqlite3
)

REM Delete backup JSON files
if exist "backup.json" (
    del "backup.json"
    echo Deleted: backup.json
)

if exist "sqlite_backup.json" (
    del "sqlite_backup.json"
    echo Deleted: sqlite_backup.json
)

if exist "sqlite_backup_clean.json" (
    del "sqlite_backup_clean.json"
    echo Deleted: sqlite_backup_clean.json
)

if exist "sqlite_data_backup.json" (
    del "sqlite_data_backup.json"
    echo Deleted: sqlite_data_backup.json
)

REM Delete migration scripts
if exist "migrate_to_postgresql.bat" (
    del "migrate_to_postgresql.bat"
    echo Deleted: migrate_to_postgresql.bat
)

if exist "setup_database.bat" (
    del "setup_database.bat"
    echo Deleted: setup_database.bat
)

REM Delete backup model file
if exist "core\model_backup.py" (
    del "core\model_backup.py"
    echo Deleted: core\model_backup.py
)

echo.
echo All old files deleted successfully!
echo.
pause
