"""The ONE fixed resume format (ATS-safe, single column) + real parse check."""
import subprocess, re, os, shutil
SOFFICE = shutil.which("soffice") or next((c for c in ["/Applications/LibreOffice.app/Contents/MacOS/soffice",
           os.path.expanduser("~/Applications/LibreOffice.app/Contents/MacOS/soffice")] if os.path.exists(c)), "soffice")
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import date
def fmt_date(s):
    if s == "present": return "Present"
    y, m = s.split("-"); return date(int(y), int(m), 1).strftime("%b %Y")

FONT, BODY = "Calibri", 10.5

def _run(p, text, bold=False, italic=False, size=BODY, color=None):
    r = p.add_run(text); r.bold, r.italic = bold, italic
    r.font.name = FONT; r.font.size = Pt(size)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    if color: r.font.color.rgb = RGBColor.from_string(color)
    return r

def _para(doc, after=0, before=0):
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_after, pf.space_before, pf.line_spacing = Pt(after), Pt(before), 1.0
    return p

def _rule(p):
    pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr"); bot = OxmlElement("w:bottom")
    for k, v in {"w:val": "single", "w:sz": "6", "w:space": "1", "w:color": "1F3A5F"}.items(): bot.set(qn(k), v)
    b.append(bot); pPr.append(b)

def _heading(doc, text):
    p = _para(doc, after=2, before=6); _run(p, text.upper(), bold=True, size=11, color="1F3A5F"); _rule(p)

def _bullet(doc, text):
    p = _para(doc, after=1); pf = p.paragraph_format
    pf.left_indent, pf.first_line_indent = Inches(0.18), Inches(-0.13)
    _run(p, "• " + text)

def _line_with_date(doc, left_bold, left_rest, right, width):
    p = _para(doc, after=1, before=3)
    p.paragraph_format.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
    _run(p, left_bold, bold=True); _run(p, left_rest); _run(p, "\t" + right)

def build_docx(r, path):
    doc = Document(); s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin"): setattr(s, side, Inches(0.6))
    s.top_margin = s.bottom_margin = Inches(0.5)
    width = s.page_width - s.left_margin - s.right_margin
    c = r["contact"]
    p = _para(doc, after=1); _run(p, c["name"], bold=True, size=17, color="1F3A5F")
    p = _para(doc, after=2); _run(p, " | ".join([c["city"], c["phone"], c["email"], c["linkedin"]]), size=10)
    if r["headline"]:
        p = _para(doc, after=2); _run(p, r["headline"], bold=True, size=10.5)
    if r["summary"]:
        _heading(doc, "Summary"); _run(_para(doc, after=1), r["summary"])

    def skills():
        _heading(doc, "Skills")
        for k, v in r["skills"].items():
            p = _para(doc, after=1); _run(p, k + ": ", bold=True); _run(p, ", ".join(v))
    def experience():
        _heading(doc, "Experience")
        for j in r["experience"]:
            _line_with_date(doc, j["title"], f", {j['company']}, {j['location']}",
                            f"{fmt_date(j['start'])} – {fmt_date(j['end'])}", width)
            for b in j["bullets"]: _bullet(doc, b)
    (skills(), experience()) if r["cfg"]["skills_first"] else (experience(), skills())

    if r["projects"]:
        _heading(doc, "Projects")
        for pj in r["projects"]:
            p = _para(doc, after=1, before=2); _run(p, pj["name"], bold=True); _run(p, " | " + pj["stack"], italic=True)
            _bullet(doc, pj["bullet"])
    _heading(doc, "Education")
    for e in r["education"]:
        _line_with_date(doc, e["degree"], f", {e['school']}, {e['location']}" + (f" | GPA {e['gpa']}" if e.get("gpa") else ""), fmt_date(e["end"]) if "-" in e["end"] else e["end"], width)
    _heading(doc, "Certifications"); _run(_para(doc), "; ".join(r["certs"]))
    doc.save(path)

def to_pdf(docx_path, outdir):
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", outdir, docx_path],
                   check=True, capture_output=True, timeout=120)
    return os.path.join(outdir, os.path.basename(docx_path).replace(".docx", ".pdf"))

def parse_check(pdf_path, r):
    """What a plain ATS text extractor sees: page count, contact, section order, every bullet intact, dates."""
    if shutil.which("pdftotext") and shutil.which("pdfinfo"):
        pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True).stdout).group(1))
        txt = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True, text=True).stdout
    else:  # no Homebrew/poppler: use pypdf instead
        from pypdf import PdfReader
        rd = PdfReader(pdf_path); pages = len(rd.pages)
        txt = "\n".join(pg.extract_text() or "" for pg in rd.pages)
    flat = re.sub(r"\s+", " ", re.sub(r"-\s*\n\s*", "-", txt))
    c = r["contact"]
    checks = {
        "pages": pages,
        "email": c["email"] in flat, "phone": c["phone"] in flat, "name_first": flat.strip().startswith(c["name"]),
        "sections_found": [h for h in ["SUMMARY", "SKILLS", "EXPERIENCE", "PROJECTS", "EDUCATION", "CERTIFICATIONS"] if h in flat],
        "bullets_intact": sum(re.sub(r"\s+", " ", b) in flat for j in r["experience"] for b in j["bullets"]),
        "bullets_total": sum(len(j["bullets"]) for j in r["experience"]),
        "dates_found": len(re.findall(r"[A-Z][a-z]{2} \d{4} – (?:[A-Z][a-z]{2} \d{4}|Present)", flat)),
    }
    return checks, txt
