A laptop runs one Python process. A dictionary maps page numbers to text. The terminal displays two counts per run. No sensors or external services are involved.

Lab 02 also runs as one Python process. It reads two small files, `notebook.txt` and `questions.json`, and keeps everything in memory. It writes nothing and opens no connection.

    notebook.txt ──→ cut_page ──→ word search ────┐
                         └──────→ meaning search ─┴→ combine → send → clue_arrives → table
    questions.json ──────────────→ both searches                          ↑
          └── page and clue ──────────────────────────────────────────────┘
