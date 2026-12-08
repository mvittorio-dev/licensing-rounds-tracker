

def test_cellar_uri_for_official_journal_links():
    from bidrounds.blocks import cellar_oj_uri
    assert cellar_oj_uri("https://eur-lex.europa.eu/eli/C/2025/3335/oj/eng/pdf") == \
        "http://publications.europa.eu/resource/oj/C_202503335"
    assert cellar_oj_uri("https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=OJ:C_202403850") == \
        "http://publications.europa.eu/resource/oj/C_202403850"
    assert cellar_oj_uri("https://azu.hr/media/x.pdf") is None


def test_pdf_block_aliases_rename_headings():
    from bidrounds.pdfblocks import _aliases
    out = _aliases({"Drava-02/02": [(0, 0)], "SZH-01": [(1, 1)]}, {"block_aliases": {"Drava-02/02": "DR-02/2"}})
    assert set(out) == {"DR-02/2", "SZH-01"}
