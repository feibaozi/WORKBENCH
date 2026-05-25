import os


def ensure_dir(path: str) -> str:
    if path and not os.path.exists(path):
        os.makedirs(path, exist_ok=True)
    return path


def get_app_data_dir() -> str:
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target = os.path.join(project_dir, ".config")
    try:
        return ensure_dir(target)
    except (PermissionError, OSError):
        base = os.getenv("APPDATA") or os.path.expanduser("~")
        target = os.path.join(base, "SalesTool")
        try:
            return ensure_dir(target)
        except (PermissionError, OSError):
            return project_dir
