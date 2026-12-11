# Browser prototype checks

The UI uses the same Python engine as the terminal client. Run the live version:

```powershell
python -X utf8 webui.py --provider groq --model openai/gpt-oss-20b
```

Open http://127.0.0.1:8765. For an offline interface preview, use `--mock` instead
of the provider/model arguments. Mock model responses are placeholders; local
source-checked routes still work.

## Responsive layouts

| Layout | CSS width | Behavior | Checked viewport |
|---|---|---|---|
| Desktop | Above 1060 px | Full sidebar and two-column question cards | 1280 × 900 |
| Tablet | 761–1060 px | Narrower sidebar and adjusted type/spacing | 820 × 1180 |
| Mobile | Up to 760 px | Sidebar hidden, full-width conversation and composer | 390 × 844 |

On 11 December 2026, the three sizes above were inspected in the in-app browser
using a separate offline preview. Document width equalled viewport width at all
three sizes (no horizontal page overflow). The mobile conversation, expanded
reply details and composer remained visible and readable. These are browser
viewport checks, not physical-device or cross-browser certification.

## Interactions

The browser check confirmed that a sample pricing question sends a message and
shows the local answer with the Jhamsikhel surcharge and registration fee.
Expanding reply details displayed the source ID, branch extraction and request
count. On mobile, New conversation restored the example questions; typing and
pressing Enter submitted a message and displayed the disabled Thinking state.
This check did not wait for that final response or make live model requests.

The implementation also includes hover transitions, focus indicators, smooth
chat scrolling and an animated loading indicator. The reduced-motion CSS rule
disables animation, transitions and smooth scrolling. These behaviors can be
reviewed in `ui/app.css` and `ui/app.js`.

For a short demonstration, resize the browser across the breakpoints, submit a
question, expand its sources, then reset the conversation. Live answer quality
is evaluated separately from these interface checks.
