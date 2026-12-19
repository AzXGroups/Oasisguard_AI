"""Build a publication-grade PDF from docs/scientific_research.md using Markdown + WeasyPrint.

Converts all inline ($...$) and display ($$...$$) LaTeX expressions into crisp typographic
HTML math (fractions, subscripts, superscripts, Greek letters, overbars, roots) so that
offline WeasyPrint produces clean academic math with zero raw LaTeX tokens.
"""

from __future__ import annotations

from pathlib import Path
import re
import markdown
import weasyprint


ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "docs" / "scientific_research.md"
PDF_PATH = ROOT / "docs" / "OasisGuard_AI_Scientific_Research_Dossier_Final.pdf"


GREEK_AND_SYMBOLS = {
    r"\leftrightarrow": "↔",
    r"\mathcal{N}": "N",
    r"\mathcal{U}": "U",
    r"\qquad": " &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; ",
    r"\quad": " &nbsp;&nbsp;&nbsp; ",
    r"\left(": "(",
    r"\right)": ")",
    r"\left[": "[",
    r"\right]": "]",
    r"\left\{": "{",
    r"\right\}": "}",
    r"\varepsilon": "ε",
    r"\epsilon": "ε",
    r"\approx": "≈",
    r"\lambda": "λ",
    r"\alpha": "α",
    r"\sigma": "σ",
    r"\theta": "θ",
    r"\Delta": "Δ",
    r"\times": "×",
    r"\infty": "∞",
    r"\hat{y}": "ŷ",
    r"^\circ": "°",
    r"\cdot": "·",
    r"\neq": "≠",
    r"\sim": "∼",
    r"\sum": "∑",
    r"\{": "{",
    r"\}": "}",
    r"\max": "<span class='m-op'>max</span>",
    r"\min": "<span class='m-op'>min</span>",
    r"\le": "≤",
    r"\ge": "≥",
    r"\pm": "±",
    r"\to": "→",
    r"\in": "∈",
    r"\,": " ",
    r"\ ": " ",
}


def _strip_braces_iter(s: str, cmd: str, wrapper_fn) -> str:
    """Replace \\cmd{...} (handling one level of nested braces) via wrapper_fn."""
    pattern = re.compile(re.escape(cmd) + r"\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}")
    while pattern.search(s):
        s = pattern.sub(lambda m: wrapper_fn(m.group(1)), s)
    return s


def _replace_frac(s: str) -> str:
    """Replace \\frac{num}{den} with inline stacked or clean typographic HTML fraction."""
    pattern = re.compile(
        r"\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}"
    )
    while pattern.search(s):
        s = pattern.sub(
            lambda m: (
                f"<span class='frac'><span class='num'>{m.group(1)}</span>"
                f"<span class='den'>{m.group(2)}</span></span>"
            ),
            s,
        )
    return s


def latex_to_html(expr: str, display: bool = False) -> str:
    s = expr.strip()

    # Replace \text{...}, \mathbf{...}, \overline{...}, \sqrt{...}
    s = _strip_braces_iter(s, r"\text", lambda inner: f"<span class='m-rm'>{inner}</span>")
    s = _strip_braces_iter(s, r"\mathbf", lambda inner: f"<b>{inner}</b>")
    s = _strip_braces_iter(
        s, r"\overline", lambda inner: f"<span class='m-over'>{inner}</span>"
    )
    s = _strip_braces_iter(
        s, r"\sqrt", lambda inner: f"√(<span class='m-rad'>{inner}</span>)"
    )

    # Fractions
    s = _replace_frac(s)

    # Symbols & Greek (longest tokens first so \left( never matches \le)
    for k in sorted(GREEK_AND_SYMBOLS, key=len, reverse=True):
        s = s.replace(k, GREEK_AND_SYMBOLS[k])

    # Superscripts & subscripts: ^{...}, _{...}, ^x, _x
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9+\-]+)", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", s)

    # Clean leftover escaped characters
    s = s.replace(r"\%", "%").replace(r"\_", "_")

    if display:
        return f"<div class='math-display'>{s}</div>"
    return f"<span class='math-inline'>{s}</span>"


def convert_markdown_with_math(md_text: str) -> str:
    placeholders: dict[str, str] = {}
    counter = 0

    def store(html_fragment: str) -> str:
        nonlocal counter
        key = f"MATHPLACEHOLDER{counter}END"
        counter += 1
        placeholders[key] = html_fragment
        return key

    # Protect fenced/inline code blocks first
    code_placeholders: dict[str, str] = {}
    code_counter = 0

    def store_code(m: re.Match) -> str:
        nonlocal code_counter
        key = f"CODEPLACEHOLDER{code_counter}END"
        code_counter += 1
        code_placeholders[key] = m.group(0)
        return key

    text = re.sub(r"`[^`\n]+`", store_code, md_text)

    # Display math $$...$$
    text = re.sub(
        r"\$\$([\s\S]+?)\$\$",
        lambda m: "\n\n" + store(latex_to_html(m.group(1), display=True)) + "\n\n",
        text,
    )

    # Inline math $...$
    text = re.sub(
        r"(?<!\$)\$(?!\$)([^\$\n]+?)(?<!\$)\$(?!\$)",
        lambda m: store(latex_to_html(m.group(1), display=False)),
        text,
    )

    # Restore code spans before Markdown conversion
    for k, v in code_placeholders.items():
        text = text.replace(k, v)

    html_body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists"],
    )

    for k, v in placeholders.items():
        html_body = html_body.replace(f"<p>{k}</p>", v)
        html_body = html_body.replace(k, v)

    # Wrap image + immediate italic caption into a <figure> block that never splits across pages
    html_body = re.sub(
        r"<p>\s*(<img [^>]+>)\s*<br\s*/?>\s*<em>([\s\S]+?)</em>\s*</p>",
        r"<figure class='doc-fig'>\1<figcaption>\2</figcaption></figure>",
        html_body,
    )
    html_body = re.sub(
        r"<p>\s*(<img [^>]+>)\s*</p>\s*<p><em>([\s\S]+?)</em></p>",
        r"<figure class='doc-fig'>\1<figcaption>\2</figcaption></figure>",
        html_body,
    )

    return html_body


CSS = """
@page {
    size: A4;
    margin: 18mm 17mm 18mm 17mm;
    @top-left {
        content: "OASISGUARD AI | TATWEER HACKATHON 2026";
        font-family: "Noto Sans", sans-serif;
        font-size: 7.8pt;
        color: #4b5563;
        letter-spacing: 0.04em;
    }
    @top-right {
        content: "SCIENTIFIC RESEARCH & VALIDATION DOSSIER";
        font-family: "Noto Sans", sans-serif;
        font-size: 7.8pt;
        color: #4b5563;
        letter-spacing: 0.03em;
    }
    @bottom-center {
        content: "Scientific Research Dossier  •  Page " counter(page) " of " counter(pages);
        font-family: "Noto Sans", sans-serif;
        font-size: 8.2pt;
        color: #374151;
    }
}

@page :first {
    @top-left { content: "OASISGUARD AI | TATWEER HACKATHON 2026"; }
    @top-right { content: "ENVIRONMENT TRACK"; }
}

body {
    font-family: "Noto Serif", "DejaVu Serif", Georgia, serif;
    font-size: 9.7pt;
    line-height: 1.48;
    color: #111827;
}

h1 {
    font-family: "Noto Sans", sans-serif;
    font-size: 17.5pt;
    font-weight: 700;
    color: #0f3d4c;
    line-height: 1.22;
    margin-top: 0;
    margin-bottom: 6pt;
}

h2 {
    font-family: "Noto Sans", sans-serif;
    font-size: 12.2pt;
    font-weight: 700;
    color: #0f3d4c;
    border-bottom: 1.2pt solid #cbd5e1;
    padding-bottom: 3pt;
    margin-top: 15pt;
    margin-bottom: 7pt;
    page-break-after: avoid;
}

h3 {
    font-family: "Noto Sans", sans-serif;
    font-size: 10.4pt;
    font-weight: 700;
    color: #1e3a5f;
    margin-top: 11pt;
    margin-bottom: 4pt;
    page-break-after: avoid;
}

h4 {
    font-family: "Noto Sans", sans-serif;
    font-size: 9.6pt;
    font-weight: 700;
    color: #1f2937;
    margin-top: 8pt;
    margin-bottom: 3pt;
    page-break-after: avoid;
}

p {
    margin-top: 0;
    margin-bottom: 6.5pt;
    text-align: left;
}

ul, ol {
    margin-top: 2pt;
    margin-bottom: 7pt;
    padding-left: 16pt;
}

li {
    margin-bottom: 2.2pt;
}

ol li {
    font-size: 9.1pt;
    line-height: 1.40;
}

hr {
    border: none;
    border-top: 0.8pt solid #d1d5db;
    margin: 10pt 0;
}

blockquote {
    background-color: #f1f5f9;
    border-left: 3pt solid #0f5c6e;
    margin: 8pt 0 10pt 0;
    padding: 7pt 10pt;
    font-size: 9.0pt;
    color: #1e293b;
    page-break-inside: avoid;
}

blockquote p {
    margin-bottom: 0;
}

code {
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 8.1pt;
    background-color: #f3f4f6;
    padding: 1pt 3pt;
    border-radius: 2pt;
    color: #0f3d4c;
    overflow-wrap: anywhere;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 8pt 0 11pt 0;
    font-family: "Noto Sans", sans-serif;
    font-size: 8.1pt;
    overflow-wrap: break-word;
    word-break: normal;
    page-break-inside: avoid;
}

thead th {
    background-color: #d9e8e6;
    color: #0f2933;
    font-weight: 700;
    text-align: left;
    padding: 5pt 6pt;
    border: 0.6pt solid #64748b;
}

tbody td {
    padding: 4.5pt 6pt;
    border: 0.5pt solid #94a3b8;
    vertical-align: top;
}

tbody tr:nth-child(even) {
    background-color: #f8fafc;
}

figure.doc-fig {
    margin: 9pt 0 11pt 0;
    padding: 6pt 8pt;
    background-color: #ffffff;
    border: 0.6pt solid #e2e8f0;
    border-radius: 3pt;
    page-break-inside: avoid;
}

figure.doc-fig img {
    max-width: 100%;
    height: auto;
    display: block;
    margin: 0 auto 5pt auto;
}

figure.doc-fig figcaption {
    font-family: "Noto Sans", sans-serif;
    font-size: 8.1pt;
    line-height: 1.38;
    color: #334155;
    font-style: italic;
}

.math-display {
    font-family: "Noto Serif", "DejaVu Serif", serif;
    font-style: italic;
    font-size: 10.3pt;
    text-align: center;
    background-color: #f8fafc;
    border: 0.5pt solid #e2e8f0;
    border-radius: 3pt;
    padding: 6pt 10pt;
    margin: 7pt 0 8pt 0;
    page-break-inside: avoid;
}

.math-inline {
    font-family: "Noto Serif", "DejaVu Serif", serif;
    font-style: italic;
}

.m-rm, .m-op {
    font-style: normal;
}

.m-op {
    font-weight: 600;
}

.m-over {
    text-decoration: overline;
}

.frac {
    display: inline-block;
    vertical-align: middle;
    text-align: center;
    margin: 0 2pt;
    font-size: 0.9em;
}

.frac > .num {
    display: block;
    padding: 0 3pt 1pt 3pt;
    border-bottom: 0.7pt solid #111827;
}

.frac > .den {
    display: block;
    padding: 1pt 3pt 0 3pt;
}
"""


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    body_html = convert_markdown_with_math(md_text)

    # Sanity guard: ensure zero unrendered '$' placeholders or LaTeX commands leaked
    if "MATHPLACEHOLDER" in body_html or "$$" in body_html:
        raise RuntimeError("Unrendered math placeholder detected in HTML output!")
    leaked = re.findall(r"\\[A-Za-z]+", re.sub(r"<code>[\s\S]*?</code>", "", body_html))
    if leaked:
        raise RuntimeError(f"Unrendered LaTeX tokens leaked into HTML: {leaked[:10]}")

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>OasisGuard AI — Scientific Research & Validation Dossier</title>
<style>{CSS}</style>
</head>
<body>
{body_html}
</body>
</html>
"""
    weasyprint.HTML(string=full_html, base_url=str(MD_PATH.parent)).write_pdf(str(PDF_PATH))
    print(f"Built PDF: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
