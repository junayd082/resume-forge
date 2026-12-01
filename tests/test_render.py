"""The fixed format survives a real DOCX -> PDF -> text round trip (what an ATS parser sees)."""
import shutil, pytest
from conftest import load_fixture
from resume_forge.render import build_docx, to_pdf, parse_check, SOFFICE

pytestmark = pytest.mark.skipif(not (shutil.which("soffice") or shutil.os.path.exists(SOFFICE)),
                                reason="LibreOffice not installed")

@pytest.mark.parametrize("name,attr", [("vikram", "resume"), ("priya", "r")])
def test_one_page_and_every_bullet_parses(tmp_path, name, attr):
    r = getattr(load_fixture(name), attr)
    docx = tmp_path / f"{name}.docx"; build_docx(r, str(docx)); pdf = to_pdf(str(docx), str(tmp_path))
    chk, _ = parse_check(pdf, r)
    assert chk["pages"] == 1
    assert chk["email"] and chk["phone"] and chk["name_first"]
    assert chk["bullets_intact"] == chk["bullets_total"]
    assert {"SUMMARY", "SKILLS", "EXPERIENCE", "EDUCATION"} <= set(chk["sections_found"])
