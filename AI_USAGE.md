# AI tool disclosure

I developed this project with AI assistance, using the assignment requirements
to guide the work. I set the project direction and free-provider constraint,
tested conversations in the UI, reviewed the replies and identified issues that
needed correction, including follow-up context, language handling and sources.

I used OpenAI Codex for code generation and revisions across the Python engine,
evaluation harness, browser UI, tests and documentation, and for debugging help.
The implementation was refined through those test-and-review iterations.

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
