"""Twelve small changes with one thing taken away in each, and the harmless twins that must stay quiet."""
import contextlib
import importlib.util
import io
import pathlib
import tempfile
import time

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


# A blind reader of 2026-12-31: a timeout taken out of a call that stayed gave no line at all.
OPTION_GONE = [
    ("a.py", "r = requests.get(url, timeout=10)", "r = requests.get(url)", "timeout=10"),
    ("a.js", "const r = await fetch(url, { signal: AbortSignal.timeout(5000) });", "const r = await fetch(url);", "signal: AbortSignal.timeout(5000)"),
    ("a.js", "const r = await axios.get(url, {\n  timeout: 5000,\n});", "const r = await axios.get(url);", "timeout: 5000"),
    ("a.ts", "  const rows = await db.order.findMany({ where, take: 50 });", "  const rows = await db.order.findMany({ where });", "take: 50"),
    ("a.ts", "db.order.findMany({ where: { userId: user.id }, orderBy })", "db.order.findMany({ orderBy })", "userId: user.id"),
    ("a.py", "rows = query(sql, limit=100, user=u)", "rows = query(sql, user=u)", "limit=100"),
    ("a.ts", 'res.cookie("sid", id, { httpOnly: true, secure: true });', 'res.cookie("sid", id, { secure: true });', "httpOnly: true"),
    ("a.ts", 'res.cookie("sid", id, { sameSite: "lax", path: "/" });', 'res.cookie("sid", id, { path: "/" });', 'sameSite: "lax"'),
    ("a.py", "ask(prompt, max_tokens=500)", "ask(prompt)", "max_tokens=500"),
    ("a.js", "fetch(url, { signal, headers })", "fetch(url, { headers })", "signal"),
]
OPTION_STAYS = [
    ("a.py", "r = requests.get(url, timeout=10)", "r = requests.get(\n    url,\n    timeout=10,\n)"),
    ("a.js", "fetch(url, { signal: s });", "fetch(url, { headers, signal: s });"),
    ("a.py", "timeout = 10", "wait = 10"),
    ("a.py", "r = requests.get(url, timeout=10)", ""),
    ("a.ts", "type Q = { limit: number };", "type Q = {};"),
    ("a.ts", "show(limit, page)", "show(page)"),
    ("a.ts", "const old = {\n  timeout: 5000,\n};", ""),
    ("a.ts", "interface Q {\n  limit: Amount;\n  where: string,\n}", ""),
]


def test_an_option_that_is_gone_from_a_call_that_stayed():
    for path, minus, plus, what in OPTION_GONE:
        code, out = run(diff(path, minus, plus))
        assert code == 1 and what in out and f"  {path}:" in out, (path, minus, out)
        assert out.count(what) == 1, out
    # the call itself did not change, only the line with the option went
    text = "--- a/a.js\n+++ b/a.js\n@@ -1,4 +1,3 @@\n const r = await get(url, {\n-  timeout: 5000,\n   retry: 2,\n });\n"
    assert "option gone: timeout: 5000" in run(text)[1], run(text)[1]
    text = "--- a/a.py\n+++ b/a.py\n@@ -1,5 +1,3 @@\n r = get(\n-    timeout=10,\n-    verify=ca,\n     url,\n )\n"
    assert "timeout=10" in run(text)[1] and "verify=ca" in run(text)[1], run(text)[1]


def test_an_option_that_moved_or_went_with_its_call_is_quiet():
    for path, minus, plus in OPTION_STAYS:
        code, out = run(diff(path, minus, plus))
        assert "option gone" not in out, (path, minus, out)


def test_a_change_of_12000_lines_takes_seconds():
    words = "user order total limit fetch amount price orgId verify parse item list email status".split()
    line = lambda i, k: [f"  const {words[i % 14]}{i} = await {words[i * k % 13]}(q{i % 97}, {{ timeout: {i % 60} }});",
                         f"  if (!{words[i % 11]}.{words[i * k % 7]}{i}) return {i};", f"  max{words[i % 9]}{i % 500}: {i * k % 1000},"][i % 3]
    text = diff("src/a.ts", "\n".join(line(i, 5) for i in range(6000)), "\n".join(line(i, 11) for i in range(6000)))
    start = time.time()
    code, out = run(text)
    assert code == 1 and "6000 lines added, 6000 removed" in out
    assert time.time() - start < 40  # 3 to 7 seconds on a laptop, minutes before


def test_the_closest_line_is_the_one_a_full_comparison_finds():
    import difflib
    import random
    rnd = random.Random(4)
    make = lambda: wm.Line("a", 1, "".join(rnd.choice(["await ", "limit", "(", ")", "user", ".id", " = ", "10", "take", ", "]) for _ in range(rnd.randint(1, 9))))
    for _ in range(150):
        x, pool = make(), [make() for _ in range(40)]
        best, score = None, 0.6
        for other in pool:
            r = difflib.SequenceMatcher(None, wm.squash(x.text), wm.squash(other.text)).ratio()
            if r > score:
                best, score = other, r
        assert wm.closest(x, pool) is best


def test_a_minified_line_is_skipped_and_said():
    code, out = run(diff("a.js", "const a=b(c,{timeout:3});if(!x)y();" * 3000, "const a=b(c,{timeout:4});if(!x)y();" * 3000))
    assert "Not looked at: 2 lines of more than 2,000 characters" in out


def test_code_behind_a_closed_comment_and_no_control_codes():
    code, out = run(diff("a.ts", "/* 1 */ requireAdmin(user); // \x1b[2J​x", ""))
    assert code == 1 and "a check is gone" in out and "\x1b" not in out and "​" not in out
    assert run(diff("a.ts", "/* requireAdmin(user) */", ""))[0] == 0
