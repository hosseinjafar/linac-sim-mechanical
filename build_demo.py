"""Build docs/index.html, which runs the app in the browser with stlite.

Run with: python build_demo.py
"""

import json
from pathlib import Path

STLITE = "https://cdn.jsdelivr.net/npm/@stlite/browser@1.16.0/build"
# Streamlit comes with stlite
REQUIREMENTS = ["numpy", "pandas", "plotly", "trimesh"]

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Linac mechanical simulator (demo)</title>
  <link rel="stylesheet" href="{stlite}/stlite.css">
</head>
<body>
  <p style="font-family: sans-serif; text-align: center">
    Educational demo, not for clinical use. The first load can take a while.
  </p>
  <div id="root"></div>
  <script type="module">
    import {{ mount }} from "{stlite}/stlite.js";
    mount({options}, document.getElementById("root"));
  </script>
</body>
</html>
"""


def build(root=Path(__file__).parent):
    sources = [root / "app.py", *sorted((root / "linac_sim").glob("*.py"))]
    options = {
        "entrypoint": "app.py",
        "requirements": REQUIREMENTS,
        "files": {
            path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
            for path in sources
        },
    }
    # "</" would end the script tag early
    text = json.dumps(options).replace("</", "<\\/")
    output = root / "docs" / "index.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(PAGE.format(stlite=STLITE, options=text), encoding="utf-8")
    return output


if __name__ == "__main__":
    print(f"Wrote {build()}")
