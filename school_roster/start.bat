@echo off
echo Installing requirements... Please wait.
pip install -r requirements.txt
echo.
echo Running migrations...
python manage.py migrate
echo.
echo Creating superuser (admin account) - you only need to do this once.
echo Please follow the prompts to set a username, email, and password.
python manage.py createsuperuser
echo.
echo Starting server...
echo Open your browser and go to http://127.0.0.1:8000
python manage.py runserver
pause