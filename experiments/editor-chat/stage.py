"""Publish the native editor build under the authenticated /soul/ deep link."""
import argparse
from pathlib import Path
from shutil import copyfile


def stage(frontend, web):
    source = Path(__file__).parent
    web.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "open.mjs", "mobile.css"):
        copyfile(source / name, web / name)
    for name in ("style.css", "editing.mjs"):
        copyfile(frontend / name, web / name)
    app = (frontend / "compiled/app.js").read_text()
    for endpoint in ("/api", "/auth/session", "/auth/complete"):
        literal = f'"{endpoint}"'
        if literal not in app:
            raise ValueError(f"Missing editor endpoint {endpoint}")
        app = app.replace(literal, f'"/soul{endpoint}"')
    (web / "app.js").write_text(app.replace("lain-tiled-editor-", "lain-native-soul-editor-"))


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("frontend", type=Path)
    args.add_argument("web", type=Path)
    options = args.parse_args()
    stage(options.frontend, options.web)
