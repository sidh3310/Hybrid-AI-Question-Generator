import os

# Project root
PROJECT = "hybrid_question_app"

# Folders to create
folders = [
    PROJECT,
    f"{PROJECT}/templates",
    f"{PROJECT}/static",
]

# Files to create
files = [
    f"{PROJECT}/app.py",
    f"{PROJECT}/requirements.txt",
    f"{PROJECT}/templates/index.html",
    f"{PROJECT}/static/style.css",
]

def create_project():
    # Create folders
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"✔ Folder created: {folder}")

    # Create empty files
    for file in files:
        if not os.path.exists(file):
            with open(file, "w", encoding="utf-8") as f:
                f.write("")  # leave empty
            print(f"✔ File created: {file}")
        else:
            print(f"⚠ File already exists: {file}")

    print("\n✅ Project structure created successfully!")

if __name__ == "__main__":
    create_project()