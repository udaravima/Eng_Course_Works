"""Build the portable teaching kit without copying a user's installed skills."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

root = Path(__file__).resolve().parents[1]
name = "university-coursework-authoring"
out = root / "dist" / f"{name}-1.0.0.zip"
out.parent.mkdir(exist_ok=True)
files = {}


def include(source, target):
    path = root / source
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError(source)
    files[target] = path.read_bytes()


for part in ("SKILL.md", "references/course-blueprint.md", "references/pedagogy-guide.md"):
    include(f"skills/{name}/{part}", f"{name}/{part}")
include("skills/README.md", "INSTALL.md")
include("skills/LICENSE", "LICENSE")
include("skills/LICENSE", name + "/LICENSE")
include("skills/LICENSE", "starter/LICENSE")
for part in ("starter/test_lab.py", "solution/test_lab.py"):
    include("skills/example/" + part, "starter/example/" + part)
for path in sorted((root / "templates/course-template").rglob("*")):
    if path.is_file() and path.name in {"README.md", "COURSE_LOG.md", "course.json", "lesson.md", "check-yourself.md", ".gitkeep"}:
        include(path, "starter/" + path.relative_to(root).as_posix())
include("scripts/build_index.py", "starter/scripts/build_index.py")
script = (root / "scripts/new_course.sh").read_text().split('echo "Next steps:"')[0]
files["starter/scripts/new_course.sh"] = script.encode()
standards = (root / "CURRICULUM_STANDARDS.md").read_text().split("## 5. Multi-Project")[0]
files["starter/CURRICULUM_STANDARDS.md"] = standards.rstrip().encode() + b"\n"
files["starter/courses/.gitkeep"] = b""
files["starter/README.md"] = b"# My courses\n\n<!-- STATS:START -->\n<!-- STATS:END -->\n\n<!-- COURSES:START -->\n<!-- COURSES:END -->\n"
files["starter/CATALOG.md"] = b"# Course catalog\n\n<!-- CATALOG:START -->\n<!-- CATALOG:END -->\n"
files["starter/foundations/README.md"] = b"""# First steps

Open a terminal in the starter folder. Run `python3 --version` to check Python.
Run `python3 example/starter/test_lab.py`. Open that file in a text editor.
A timer expires when the time spent waiting reaches the limit.
Replace `return None` with a comparison. Test before, at and after the limit.
Compare with `example/solution/test_lab.py`. Both times use seconds.
"""
with ZipFile(out, "w") as archive:
    for path, data in sorted(files.items()):
        archive.writestr(ZipInfo(path), data)
digest = sha256(out.read_bytes()).hexdigest()
out.with_suffix(".zip.sha256").write_text(f"{digest}  {out.name}\n")
print(out.name, digest)
