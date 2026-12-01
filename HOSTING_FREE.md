# Free hosting on PythonAnywhere (step by step)

Free "Beginner" account: 1 web app at https://YOURNAME.pythonanywhere.com, 512 MB disk, 100 CPU-seconds/day,
files stay saved (so SQLite + photos are kept). Limits: no custom domain, the web app must be renewed every month
(Web tab -> button "Run until 1 month from today"), 1 card PDF costs ~0.5 CPU-second.

1. Sign up (Beginner/free): https://www.pythonanywhere.com  -> remember USERNAME.
2. Files tab -> Upload `RPSA_project.zip`. Open a **Bash console** and run:
       unzip RPSA_project.zip
       cd rpsa_project
       mkvirtualenv rpsa --python=python3.12        (use a Python version PythonAnywhere lists)
       pip install -r requirements.txt
       python manage.py migrate
       python manage.py create_main_approver --username rpsa_approver
       python manage.py collectstatic --noinput
3. Web tab -> **Add a new web app** -> Manual configuration -> same Python version.
   * Virtualenv: /home/USERNAME/.virtualenvs/rpsa
   * Source code AND Working directory: /home/USERNAME/rpsa_project
   * Static files: URL `/static/`  -> /home/USERNAME/rpsa_project/staticfiles
                   URL `/media/`   -> /home/USERNAME/rpsa_project/media
   * Click the **WSGI configuration file** link, delete everything, paste (change USERNAME and the secret key):
         import os, sys
         sys.path.insert(0, '/home/USERNAME/rpsa_project')
         os.environ['DJANGO_SETTINGS_MODULE'] = 'rpsa.settings'
         os.environ['RPSA_DEBUG'] = '0'
         os.environ['RPSA_SECRET_KEY'] = 'PUT-A-LONG-RANDOM-TEXT-HERE-50-characters-or-more'
         os.environ['RPSA_ALLOWED_HOSTS'] = 'USERNAME.pythonanywhere.com'
         os.environ['RPSA_CSRF_ORIGINS'] = 'https://USERNAME.pythonanywhere.com'
         from django.core.wsgi import get_wsgi_application
         application = get_wsgi_application()
4. Web tab -> green **Reload** button. Open https://USERNAME.pythonanywhere.com
5. Admin -> Card settings: upload the seal (muhar) image.

Problems? Web tab -> Error log. DisallowedHost = fix RPSA_ALLOWED_HOSTS; CSRF failed = fix RPSA_CSRF_ORIGINS;
no CSS = collectstatic + /static/ mapping; photos missing = /media/ mapping; ModuleNotFoundError = virtualenv path.

Every month: log in and press "Run until 1 month from today". Regularly download db.sqlite3 and the media folder as backup.
Update later: upload new files, run `python manage.py migrate` and `collectstatic`, press Reload.

## Updating a site that is already live (keeps your database and photos)
In a Bash console on PythonAnywhere (upload the new zip first, change the folder name to yours):
    cd ~
    unzip -o RPSA_project.zip -d rpsa_update
    cp -r rpsa_update/rpsa_project/portal rpsa_update/rpsa_project/rpsa rpsa_update/rpsa_project/requirements.txt rpsa_update/rpsa_project/manage.py ~/RPSA_project_dec/rpsa_project/
    cd ~/RPSA_project_dec/rpsa_project
    workon rpsa
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py collectstatic --noinput
Then Web tab -> Reload. (db.sqlite3 and the media folder are not touched.)
