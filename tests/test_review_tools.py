import io
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills/code-reviewer-agent/scripts"))
import review_tools as rt  # noqa: E402

DIFF_AUTH = """diff --git a/src/auth/session.ts b/src/auth/session.ts
--- a/src/auth/session.ts
+++ b/src/auth/session.ts
@@ -1,2 +1,3 @@
+const cookie = setCookie(token)
"""
DIFF_DOCS = """--- a/docs/intro.md
+++ b/docs/intro.md
@@ -1 +1 @@
-Hello
+Hello there
"""


def tmp_repo():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "src").mkdir()
    (d / "src/app.py").write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")
    return d


def test_auth_diff_triggers_security():
    hits = rt.find_triggers(DIFF_AUTH)
    assert "security" in hits and "money" not in hits


def test_docs_diff_has_no_trigger():
    assert rt.find_triggers(DIFF_DOCS) == {}


def test_migration_triggers_data():
    diff = "+++ b/db/migrations/004_add.sql\n+alter table orders add column owner_id uuid;\n"
    assert "data" in rt.find_triggers(diff)


def test_lint_good_findings_and_verdict():
    d = tmp_repo()
    text = "src/app.py:2 | Major | value is never validated | check the range before use\n"
    problems, counts = rt.lint(text, d)
    assert problems == [] and counts["Major"] == 1
    assert rt.verdict(counts).startswith("MERGE WITH OWNER YES")


def test_lint_catches_bad_line_and_missing_file():
    d = tmp_repo()
    text = "looks risky\nsrc/none.py:1 | Minor | x | rename the variable clearly\nsrc/app.py:99 | Minor | y | add a test here\n"
    problems, _ = rt.lint(text, d)
    joined = " ".join(problems)
    assert "not 'FILE:LINE" in joined and "file not found" in joined and "outside 1..3" in joined


def test_lint_bad_severity_and_short_fix():
    problems, _ = rt.lint("a.py:1 | High | bad | fix it\nb.py:2 | Minor | thing | fix\n", None)
    joined = " ".join(problems)
    assert "not Critical, Major or Minor" in joined and "too short" in joined


def test_none_is_safe():
    problems, counts = rt.lint("none\n", None)
    assert problems == [] and rt.verdict(counts) == "SAFE TO MERGE"


def test_critical_exit_code():
    d = tmp_repo()
    f = d / "findings.txt"
    f.write_text("src/app.py:1 | Critical | any caller can read any row | add the owner check before the read\n")
    code = rt.main(["lint", str(f), "--root", str(d)], out=io.StringIO())
    assert code == 4


# False positives found in review. Each failed on the substring matcher.

def test_profiles_path_does_not_trigger_uploads():
    diff = "--- a/src/user/profiles.ts\n+++ b/src/user/profiles.ts\n@@ -1 +1 @@\n+export const n = 1\n"
    assert "uploads" not in rt.find_triggers(diff)


def test_comment_only_line_does_not_trigger_security():
    diff = "--- a/src/ui/Button.tsx\n+++ b/src/ui/Button.tsx\n@@ -1 +1,2 @@\n+// tokens refreshed here\n+const n = count + 1\n"
    hits = rt.find_triggers(diff)
    assert "security" not in hits


def test_plain_tsx_logic_change_does_not_trigger_browser():
    diff = "--- a/src/ui/useTotals.tsx\n+++ b/src/ui/useTotals.tsx\n@@ -1 +1 @@\n+const total = items.reduce((a, b) => a + b, 0)\n"
    assert "browser" not in rt.find_triggers(diff)


def test_tsx_markup_with_layout_words_triggers_browser():
    diff = "--- a/src/ui/Card.tsx\n+++ b/src/ui/Card.tsx\n@@ -1 +1 @@\n+return <div className=\"grid gap-4\">{children}</div>\n"
    assert "browser" in rt.find_triggers(diff)


def test_css_file_triggers_browser():
    diff = "--- a/src/ui/card.css\n+++ b/src/ui/card.css\n@@ -1 +1 @@\n+.card { padding: 8px }\n"
    assert "browser" in rt.find_triggers(diff)


def test_tsconfig_does_not_trigger_secrets():
    diff = "--- a/tsconfig.json\n+++ b/tsconfig.json\n@@ -1 +1 @@\n+  \"strict\": true\n"
    assert "secrets" not in rt.find_triggers(diff)


def test_deleted_migration_keeps_its_path():
    diff = "--- a/db/migrations/003_orders.sql\n+++ /dev/null\n@@ -1 +0,0 @@\n-create table orders (id int);\n"
    hits = rt.find_triggers(diff)
    assert "data" in hits
    assert any("db/migrations/003_orders.sql" in h for h in hits["data"])
    assert "/dev/null" not in rt.parse_diff(diff)


def test_content_word_needs_a_word_boundary():
    diff = "--- a/src/lib/math.ts\n+++ b/src/lib/math.ts\n@@ -1 +1 @@\n+const pricelessness = tokenizer(text)\n"
    hits = rt.find_triggers(diff)
    assert "money" not in hits and "security" not in hits


def test_env_file_triggers_secrets():
    diff = "--- a/.env.example\n+++ b/.env.example\n@@ -1 +1 @@\n+API_URL=\n"
    assert "secrets" in rt.find_triggers(diff)
