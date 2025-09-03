import shutil
import os

folders_to_delete = [
    'db.sqlite3',
    'musicman/migrations',
    'musicman/__pycache__',
    'pymusic/__pycache__',
]

for path in folders_to_delete:
    if os.path.isdir(path):
        shutil.rmtree(path)
    elif os.path.isfile(path):
        os.remove(path)

print("Cleaned old db, migrations, and cache.")
