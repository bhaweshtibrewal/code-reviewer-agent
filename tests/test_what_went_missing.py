"""Twelve small changes with one thing taken away in each, and the harmless twins that must stay quiet."""
import contextlib
import importlib.util
import io
import pathlib
import tempfile

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "skills/code-reviewer-agent/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


wm, rt = load("what_went_missing"), load("review_tools")


def diff(path, minus, plus):
    a, b = minus.splitlines(), plus.splitlines()
    return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -{10 if a else 0},{len(a)} +{10 if b else 0},{len(b)} @@\n" + "".join(f"-{x}\n" for x in a) + "".join(f"+{x}\n" for x in b)


def run(text, root=None):
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "my, change.diff"
        f.write_text(text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = wm.main([str(f)] + (["--root", str(root)] if root else []))
        return code, out.getvalue()


PLANTED = [
    ("TESTS", "a.test.ts", 'it("refuses a stranger, always", () => {', ""),
    ("TESTS", "tests/test_a.py", "    assert total == 1234.50", "    assert total == 1230.00"),
    ("TESTS", "a.test.ts", 'it("adds", () => {', 'it.skip("adds", () => {'),
    ("CHECKS", "api.ts", "  where: { id, orgId: user.orgId },", "  where: { id },"),
    ("CHECKS", "main.py", "def read(id: int, user=Depends(current_user)):", "def read(id: int):"),
    ("CHECKS", "form.ts", "const body = Schema.parse(await req.json());", "const body = await req.json();"),
    ("ERRORS", "job.py", "", "try:\n    send()\nexcept Exception:\n    pass"),
    ("NUMBERS", "cfg.ts", "export const MAX_UPLOAD_MB = 10;", "export const MAX_UPLOAD_MB = 1,000;"),
    ("RULES", "x.ts", "", "// @ts-ignore"),
    ("RULES", ".github/workflows/ci.yml", "", "        continue-on-error: true"),
    ("DATA", "migrations/2026-12-31_x.sql", "", 'alter table orders drop column "note";'),
    ("PACKAGES", "package.json", "", '    "left-pad-pro": "^1.0.0"'),
]
QUIET = [
    ("api.ts", "  const user = await requireUser(req);\n  const x = 1;", "  const x = 1;\n    const user = await requireUser(req);"),
    ("api.ts", "  if (!user) return null;", "  if (!user) throw new Error('no');"),
    ("a.test.ts", 'it("adds", () => {', 'it("adds two numbers", () => {'),
    ("notes.md", "Only test 10 users. TODO", "Test 20 users. TODO"),
    ("ui.tsx", '  <p className="mt-10">Hi</p>', '  <p className="mt-20">Hi</p>'),
    ("package.json", '    "zod": "^4.0.0"', '    "zod": "^4.1.0"'),
    ("api.ts", "// check the owner(id) first", ""),
]


def test_each_planted_loss_is_named():
    for kind, path, minus, plus in PLANTED:
        code, out = run(diff(path, minus, plus))
        assert code == 1 and f"\n{kind}. " in out and f"  {path}:1" in out, (kind, path, out)


def test_harmless_twins_stay_quiet():
    for path, minus, plus in QUIET:
        code, out = run(diff(path, minus, plus))
        assert code == 0 and "Now read what was added" in out, (path, out)


def test_sample_change():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = wm.main([str(SCRIPTS / "sample-change.diff")])
    assert code == 1 and "12 to answer" in out.getvalue(), out.getvalue()


def test_removed_export_still_used():
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "use.js").write_text("// formatOrder in a comment\nshow(formatOrder(o));\n")
        text = diff("orders.js", "export function formatOrder(o) { return o.id; }", "")
        code, out = run(text, d)
        assert "formatOrder is gone and still used in use.js:2" in out, out
        (pathlib.Path(d) / "use.js").write_text("show(1);\n")
        assert "no use left in 1 files" in run(text, d)[1]


def test_nothing_read_is_never_ok():
    for text in ("", "hello, world\n", "diff --git a/x.png b/x.png\nBinary files a/x.png and b/x.png differ\n"):
        code, out = run(text)
        assert code == 2 and "NOTHING READ" in out, out
    assert wm.main(["missing.diff"]) == 2


def test_lines_that_look_like_headers_inside_a_change():
    code, out = run(diff("q.sql", "-- old comment\n++ x", "-- new comment"))
    assert code == 0 and "1 files, 1 lines added, 2 removed" in out, out


def test_lint_asks_for_proof_only_when_told():
    line = "src/a.ts:1 | Critical | any customer reads any order | add the owner to the query"
    assert rt.lint(line, None)[0] == []
    assert "needs a fifth part" in rt.lint(line, None, True)[0][0]
    assert rt.lint(line + " | proof: GET /orders/2 as customer 1 gives 200", None, True)[0] == []
    assert rt.lint("src/a.ts:1 | Minor | odd name | call it total instead", None, True)[0] == []
