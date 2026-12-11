# AI tool disclosure

OpenAI Codex assisted with the implementation and revision of the Python engine,
evaluation harness, browser UI, tests, debugging and documentation. This was
AI-assisted development; it is not presented as work completed without AI tools.

Groq-hosted GPT-OSS 20B is used for the current chat and evaluation runs. Earlier
experiments used GPT-OSS 120B and other documented provider/model combinations;
their results are kept separate.

The source-audit annotations were also assisted by Codex. They are not independent
human review. The earlier automated judge failed its calibration gate and was not
used to supply validated quality scores. Full review of the current evaluation
remains unfinished; available checks and limitations are described in NOTES.md.

The repository records the code, tests, source snapshots, request accounting and
review provenance so these claims can be inspected. Test results do not establish
that every generated answer is correct.
