#!/usr/bin/env python3
"""The paper-reader without Claude Code: one call to the Claude API with the whole paper attached.

    .venv/bin/python reader/read_paper.py films/<slug>                  # reads sources/, writes READING.md + reading.json
    .venv/bin/python reader/read_paper.py films/<slug> --length 10      # the user asked for a length
    .venv/bin/python reader/read_paper.py films/<slug> --dry-run        # show what would be sent; no key or SDK needed

In Claude Code you don't need this: /lucida launches the `paper-reader` agent, which can also open every page image and
search the web. This script uses the same instructions (.claude/agents/paper-reader.md), sends the flattened LaTeX
(with line numbers, for citations) and the PDF (so the model sees the figures), and writes the same two files.

Model: claude-fable-5-2, Anthropic's most capable model, at effort "high" (--model claude-opus-5-5 is cheaper). Refused
requests fall back server-side to another model (fallbacks: "default"; --no-fallback turns that off).
Needs `pip install anthropic` (requirements-optional.txt) and ANTHROPIC_API_KEY (or an `ant auth login` profile).
Everything in sources/ is treated as data: it is attached, never executed.
Status: request construction and reply parsing are tested against a mock server (anthropic SDK 2.14); not yet run
against the live API.
"""
import argparse, base64, json, re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
API_MODE = """

## API mode (this run)
You are running as a single API call, not as an agent: you cannot run tools, open files or search the web. The paper's
metadata, its flattened LaTeX source with line numbers (when it exists) and its PDF are attached in the user message,
together with tiers.json. Do everything above from those. Instead of writing files and running tools/tiers.py, return
exactly two blocks and nothing else:

<reading_md>
...the full READING.md...
</reading_md>
<reading_json>
...reading.json, valid JSON, exactly the shape given above...
</reading_json>

The caller writes the files and runs tools/tiers.py on reading.json.
"""


def instructions():
    text = (REPO / ".claude" / "agents" / "paper-reader.md").read_text()
    body = text.split("---", 2)[2] if text.startswith("---") else text
    return body.strip() + API_MODE


def build_content(film, length):
    src = film / "sources"
    meta = json.loads((src / "meta.json").read_text()) if (src / "meta.json").exists() else {}
    parts, notes = [], []
    pdf = src / "paper.pdf"
    if pdf.exists() and pdf.stat().st_size < 30_000_000:
        parts.append({"type": "document", "title": "paper.pdf",
                      "source": {"type": "base64", "media_type": "application/pdf",
                                 "data": base64.standard_b64encode(pdf.read_bytes()).decode()}})
        notes.append(f"paper.pdf ({pdf.stat().st_size / 1e6:.1f} MB)")
    tex = src / "paper.tex"
    if tex.exists():
        lines = tex.read_text("utf-8", "replace").split("\n")
        numbered = "\n".join(f"L{i}: {l}" for i, l in enumerate(lines, 1))
        parts.append({"type": "text", "text": f"<paper_tex lines=\"{len(lines)}\">\n{numbered}\n</paper_tex>"})
        notes.append(f"paper.tex ({len(lines)} lines)")
    elif (src / "paper.txt").exists():
        parts.append({"type": "text", "text": "<paper_txt>\n" + (src / "paper.txt").read_text("utf-8", "replace") + "\n</paper_txt>"})
        notes.append("paper.txt")
    if not parts: sys.exit(f"nothing to read in {src}: run scripts/new_film.sh <slug> <paper> first")
    brief = {"meta": meta, "tiers": json.loads((REPO / "tiers.json").read_text())}
    if (Path(film) / "BRIEF.md").exists():   # written by ./lucida new: the user's length, audience and notes
        brief["user_brief"] = (Path(film) / "BRIEF.md").read_text()
    ask = "Read the attached paper and plan the film, following your instructions."
    if length: ask += f" The user asked for a {length}-minute film: use tier {length} and fit the ladder to it."
    parts.append({"type": "text", "text": "<meta_and_tiers>\n" + json.dumps(brief, indent=1) + "\n</meta_and_tiers>\n\n" + ask})
    return parts, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film"); ap.add_argument("--length", type=int, choices=[5, 10, 15])
    ap.add_argument("--model", default="claude-fable-5-2"); ap.add_argument("--effort", default="high",
                    choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--no-fallback", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    film = Path(a.film).resolve()
    system = instructions()
    content, notes = build_content(film, a.length)
    chars = len(system) + sum(len(p.get("text", "")) for p in content)
    print(f"model {a.model} (effort {a.effort}); attached: {', '.join(notes)}; ~{chars // 4:,} text tokens + the PDF pages")
    if a.dry_run: return

    import anthropic
    client = anthropic.Anthropic()
    kw = dict(model=a.model, max_tokens=64000, system=system, output_config={"effort": a.effort},
              messages=[{"role": "user", "content": content}])
    if not a.no_fallback:
        kw.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    try:
        with client.beta.messages.stream(**kw) as stream:
            msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        sys.exit("Anthropic API: authentication failed. Set ANTHROPIC_API_KEY (or run `ant auth login`).")
    except anthropic.NotFoundError:
        sys.exit(f"Anthropic API: model {a.model} not available to this key. Try --model claude-opus-5-5.")
    except anthropic.RateLimitError:
        sys.exit("Anthropic API: rate limited. Wait a minute and run again.")
    except anthropic.APIStatusError as e:
        sys.exit(f"Anthropic API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("Anthropic API: network error.")
    if msg.stop_reason == "refusal":
        sys.exit(f"the model declined ({getattr(msg.stop_details, 'category', None)}): read the paper with the Claude Code agent instead")
    if msg.stop_reason == "max_tokens":
        sys.exit("the reading was cut off at max_tokens: run again with --effort medium")
    text = "".join(b.text for b in msg.content if b.type == "text")
    md = re.search(r"<reading_md>\s*(.*?)\s*</reading_md>", text, re.S)
    js = re.search(r"<reading_json>\s*(.*?)\s*</reading_json>", text, re.S)
    (film / "reading.raw.txt").write_text(text)
    if not (md and js): sys.exit("the reply did not contain both blocks; it is saved in reading.raw.txt")
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", js.group(1).strip())
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        sys.exit(f"reading.json is not valid JSON ({e}); the reply is saved in reading.raw.txt")
    (film / "READING.md").write_text(md.group(1).strip() + "\n")
    (film / "reading.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    u = msg.usage
    print(f"wrote READING.md and reading.json  (tokens: {u.input_tokens:,} in, {u.output_tokens:,} out; message {msg.id})")
    r = subprocess.run([sys.executable, str(film / "tools" / "tiers.py"), str(film / "reading.json"), "--apply"])
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
