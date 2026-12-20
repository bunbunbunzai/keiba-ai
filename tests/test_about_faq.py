import pathlib

SRC = (pathlib.Path(__file__).resolve().parents[1] / "site" / "build.py").read_text(encoding="utf-8")

QUESTIONS = ["予想は無料で見られますか", "どのAIが予想していますか", "予想はいつ公開されますか",
             "過去の予想と結果は見られますか", "全頭くんとは何ですか", "「AI vs あなた」とは何ですか"]


def test_about_faq_has_new_questions_in_page_and_ld():
    about = SRC[SRC.index('ABOUT = f"""'):SRC.index("FAQ_LD = {")]
    ld = SRC[SRC.index("FAQ_LD = {"):SRC.index("CONTACT = ")]
    for q in QUESTIONS:
        assert f"<h3>{q}</h3>" in about
        assert f'"name": "{q}"' in ld
    assert ld.count('"@type": "Question"') == about.count("<h3>", about.index("<h2>よくある質問</h2>"), about.index("<h2>データについて</h2>"))
