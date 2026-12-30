# Write your own engineering course

Download the asset named `university-coursework-authoring-1.0.0.zip` and its `.sha256` file from the **skill-v1.0.0** release. The automatic source archives contain the whole repository.

## Check and install

From the downloads folder on Linux, run these commands. On macOS, use `shasum -a 256 -c` for the first command. On Windows you can use a Linux terminal through WSL.

```sh
sha256sum -c university-coursework-authoring-1.0.0.zip.sha256
unzip university-coursework-authoring-1.0.0.zip -d coursework-kit
cd coursework-kit
```

Continue only if the check says OK. Read `university-coursework-authoring/SKILL.md` and its two guides. Copy the entire `university-coursework-authoring` folder into the skills directory your assistant uses. For a personal Codex setup, use `~/.agents/skills/`. If that folder already contains this skill, compare the two versions first. Start a new session in your course repository.

Try asking “Use $university-coursework-authoring to teach a beginner why a timer can expire. Include a laptop exercise. Keep all changes local.”

## Start a separate course collection

Keep your work outside the installed skill. If your project already has course tools, use them. Otherwise copy the extracted `starter` directory to a new folder. Open a terminal there. You need Bash and Python 3.10 or newer. Git is optional.

```sh
python3 example/solution/test_lab.py
bash scripts/new_course.sh timing "How timers work"
python3 scripts/build_index.py --validate-only
python3 scripts/build_index.py
python3 scripts/build_index.py --check
```

Expect the example to pass and the catalog to show one draft. The template still needs your lesson and exercises. Try the example in `example/starter` before reading the solution. For local version history, run `git init` in your new folder and review the files before committing. Nothing is uploaded automatically.

## Update

Download the next release into a fresh directory. Verify its checksum and compare the guides and tools. Keep a backup of your custom instructions. Replace only the installed skill folder and review starter changes separately. Leave your own courses in place.

## Build from source

From the repository root run `python3 scripts/package_skill.py`. The ZIP and its SHA-256 checksum appear in `dist/`. The builder reads the repository files on disk. Use a clean checkout of the release tag.

## License

The MIT license applies only to the downloadable skill bundle, including its starter tools and examples. Course materials in the wider repository keep their existing terms.
