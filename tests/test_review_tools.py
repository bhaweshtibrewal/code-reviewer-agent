import io
import pathlib
import sys
import tempfile
import time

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


# Risky diffs that used to print "one normal review is enough".

def diff_of(path, *added):
    return f"--- a/{path}\n+++ b/{path}\n@@ -1 +1,{len(added)} @@\n" + "".join(f"+{ln}\n" for ln in added)


def triggers_output(diff):
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "c.diff").write_text(diff, encoding="utf-8")
    out = io.StringIO()
    assert rt.main(["triggers", str(d / "c.diff")], out=out) == 0
    return out.getvalue()


RISKY = [
    ("money", "src/a.ts", ["const p = await stripe.paymentIntents.create({ total: body.total })"]),
    ("security", "src/a.ts", ["app.get('/admin/users', list)"]),
    ("money", "src/a.ts", ['router.post("/api/billing/plan", save)']),
    ("money", "src/a.ts", ["app.post(`/webhooks/orders`, handle)"]),
    ("security", "app/urls.py", ["path('admin/users/', views.users),"]),
    ("security", "deploy/site.conf", ["  location /admin {"]),
    ("security", "src/a.ts", ["el.innerHTML = name"]),
    ("security", "src/a.tsx", ["<p dangerouslySetInnerHTML={{ __html: bio }} />"]),
    ("security", "src/a.ts", ["const r = await fetch(req.query.url)"]),
    ("security", "src/a.ts", ["const { url } = req.query", "const r = await fetch(url)"]),
    ("security", "src/a.ts", ["const r = await fetch(`https://${req.query.host}/feed`)"]),
    ("security", "app/a.py", ["r = requests.get(request.args.get('u'), timeout=5)"]),
    ("security", "src/a.ts", ["res.redirect(req.query.next)"]),
    ("security", "src/a.ts", ["res.redirect(302, req.query.next)"]),
    ("security", "src/a.ts", ["window.location.href = searchParams.get('next')"]),
    ("security", "src/a.ts", ["execSync('convert ' + name)"]),
    ("security", "app/a.py", ["subprocess.run(cmd, shell=True)"]),
    ("security", "app/a.py", ["os.system('rm ' + name)"]),
    ("security", "src/a.ts", ["const v = eval(input)"]),
    ("security", "src/a.ts", ["const f = new Function(body)"]),
    ("security", "src/a.ts", ['db.query("SELECT * FROM users WHERE id = " + id)']),
    ("security", "src/a.ts", ["db.query(`SELECT * FROM users WHERE id = ${id}`)"]),
    ("security", "src/a.ts", ["const q = `", "  select * from users", "  where id = ${id}", "`"]),
    ("security", "app/a.py", ["cur.execute(f\"SELECT * FROM users WHERE id = {uid}\")"]),
    ("security", "app/a.py", ["cur.execute(\"DELETE FROM users WHERE id = %s\" % uid)"]),
    ("security", "app/a.py", ["data = pickle.loads(blob)"]),
    ("security", "app/a.py", ["cfg = yaml.load(text)"]),
    ("security", "app/a.py", ["r = client.get(u, verify=False)"]),
    ("security", "src/a.ts", ["if (!user.isAdmin) return"]),
    ("security", "src/a.ts", ["const t = user.accessToken"]),
    ("secrets", "src/a.ts", ["const k = config.apiKey"]),
    ("secrets", "src/a.ts", ["const k = process.env.STRIPE_SECRET_KEY"]),
    ("money", "src/a.ts", ['import Stripe from "stripe"']),
    ("money", "src/a.ts", ["razorpay.orders.create({ n })"]),
    ("money", "src/a.ts", ["const n = plan.unitAmount"]),
]


def test_risky_diffs_reach_a_specialist():
    missed = [(area, lines) for area, path, lines in RISKY if area not in rt.find_triggers(diff_of(path, *lines))]
    assert missed == []


ORDINARY = {
    "regex exec": ("src/lib/slug.ts", ["const m = SLUG_RE.exec(title)", "return m ? m[1].toLowerCase() : fallback"]),
    "fixed fetch": ("src/lib/items.ts", ["const res = await fetch(`/api/items/${params.id}`)", "return res.json()"]),
    "bound sql": ("src/lib/items.ts", ['const r = await db.query("SELECT id FROM items WHERE id = $1", [id])',
                                       "const s = await sql`SELECT id FROM items WHERE id = ${id}`"]),
    "python bound sql": ("app/items.py", ['cur.execute("SELECT id FROM items WHERE id = %s", (item_id,))']),
    "model eval": ("train/run.py", ["model.eval()", "out = model.generate(x, max_tokens=256)"]),
    "object url": ("src/lib/save.ts", ["URL.revokeObjectURL(link)", "const o = { maxTokens: 512, nextPageToken: n }"]),
    "subprocess list": ("tools/build.py", ['subprocess.run(["git", "status"], check=True)']),
    "words in text": ("src/lib/text.ts", ['const msg = `Select a file from ${folder} and update the set`']),
    "nav link": ("src/lib/menu.ts", ['{ label: "Sign in", href: "/login" },', '{ label: "Help", href: "/help" },']),
    "asset and import": ("src/lib/pics.ts", ['import { list } from "../admin-ui/list"', 'const bg = "/img/login/bg.png"']),
    "redirect to a fixed page": ("src/lib/go.ts", ['redirect("/thanks")', 'location.href = "/home"']),
    "clear a box": ("src/lib/box.ts", ['box.innerHTML = ""', "expect(box.innerHTML).toBe(x)"]),
    "docs": ("docs/setup.md", ["Open the page and run `npm test`. Do not use innerHTML or eval(x)."]),
}


def test_ordinary_diffs_stay_without_a_trigger():
    assert len(ORDINARY) >= 10
    noisy = {name: rt.find_triggers(diff_of(path, *lines)) for name, (path, lines) in ORDINARY.items()}
    assert {n: h for n, h in noisy.items() if h} == {}


def test_no_hit_says_what_was_looked_for_and_never_is_enough():
    text = triggers_output(DIFF_DOCS)
    assert "enough" not in text and "a person still decides" in text.lower()
    for area in rt.TRIGGERS:
        assert area in text
    assert "1 file" in text


def test_empty_diff_says_nothing_was_checked():
    # Regression (v0.6.0): an empty diff printed "nothing was checked" and still exited 0, which reads as a pass.
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "c.diff").write_text("", encoding="utf-8")
    out = io.StringIO()
    assert rt.main(["triggers", str(d / "c.diff")], out=out) == 2
    assert "nothing was checked" in out.getvalue()


def test_a_vague_proof_is_not_proof():
    # Regression (v0.6.0): any two words after "proof:" passed lint --proof.
    base = "src/a.ts:1 | Critical | any customer reads any order | add the owner to the query | proof: "
    for vague in ("looks bad", "it is obviously wrong", "trust me, this is clearly a bug", "see the code above",
                  "looks bad, doesn't it", "it's obviously broken here", "this is wrong (obviously)"):
        assert any("proof" in p for p in rt.lint(base + vague, None, True)[0]), vague
    for real in ("GET /orders/2 as customer 1 gives 200",
                 "an order of 100 with discount 80 now costs 20",
                 'the removed test "another customer cannot read the order" fails when it is put back',
                 'the skipped test "a failed card is an error" fails when it runs',
                 "not run: POST /export?account_id=7 as a member of account 3 should give 403"):
        assert rt.lint(base + real, None, True)[0] == [], real


def test_triggers_says_how_many_more_hits_it_left_out():
    diff = "".join(f"--- a/x{i}.js\n+++ b/x{i}.js\n@@ -0,0 +1 @@\n+const password = read(key);\n" for i in range(5))
    assert "and 2 more" in triggers_output(diff)


def test_reference_table_equals_the_code():
    ref = pathlib.Path(rt.__file__).resolve().parents[1] / "references/trigger-table.md"
    rows = {}
    for line in ref.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[0] in rt.TRIGGERS:
            rows[cells[0]] = [set() if c == "none" else {x.strip().strip("`") for x in c.split(",")} for c in cells[1:5]]
    code = {a: [set(paths), set(rt.ROUTES.get(a, [])), set(words), {n for n, _ in rt.SHAPES.get(a, [])}]
            for a, (paths, words) in rt.TRIGGERS.items()}
    assert rows == code


# From an independent review on 31 December 2026: ways a change or an empty file got past the script.
def lint_run(text, *more):
    f = pathlib.Path(tempfile.mkdtemp()) / "findings.txt"
    f.write_text(text, encoding="utf-8")
    out = io.StringIO()
    return rt.main(["lint", str(f), *more], out), out.getvalue()


def test_an_empty_findings_file_is_not_a_pass():
    for text in ("", "\n\n", "# Findings\n"):
        code, out = lint_run(text)
        assert code == 1 and "nothing was reviewed" in out and "SAFE" not in out, (text, out)
    code, out = lint_run("I could not read the diff.\n")
    assert code == 1 and "SAFE" not in out
    code, out = lint_run("# Findings\nNone\n")
    assert code == 0 and "SAFE TO MERGE" in out


def test_a_missing_file_is_exit_2():
    out = io.StringIO()
    assert rt.main(["triggers", "no-such.diff"], out) == 2 and "nothing was read" in out.getvalue()


def test_a_line_that_looks_like_a_file_header_is_content():
    diff = "--- a/x.js\n+++ b/x.js\n@@ -0,0 +1,4 @@\n+/*\n+++ n.md\n+*/\n+eval(req.query.x);\n"
    assert set(rt.parse_diff(diff)) == {"x.js"}
    assert "shell or eval call" in str(rt.find_triggers(diff))


def test_code_behind_a_comment_or_a_lone_line_break_is_read():
    for line in ("/**/ eval(req.query.x)", "/* a */ /* b */eval(req.query.x)", "*/ eval(req.query.x)", "// a\reval(req.query.x)",
                 "// a eval(req.query.x)"):
        diff = f"--- a/x.js\n+++ b/x.js\n@@ -0,0 +1 @@\n+{line}\n"
        assert "shell or eval call" in str(rt.find_triggers(diff)), repr(line)
    assert not rt.find_triggers("--- a/x.js\n+++ b/x.js\n@@ -0,0 +1 @@\n+/* eval(req.query.x) */\n")


def test_a_very_long_line_is_skipped_and_said():
    f = pathlib.Path(tempfile.mkdtemp()) / "c.diff"
    f.write_text("--- a/x.js\n+++ b/x.js\n@@ -0,0 +1 @@\n+" + '"select a ' * 20000 + "\n", encoding="utf-8")
    out, start = io.StringIO(), time.time()
    assert rt.main(["triggers", str(f)], out) == 0
    assert time.time() - start < 10 and "1 line of more than 2,000 characters" in out.getvalue()


def test_many_sql_words_after_one_backtick_take_no_time():
    diff = "--- a/x.js\n+++ b/x.js\n@@ -0,0 +1,20001 @@\n+`\n" + "+ where x order by\n" * 20000
    start = time.time()
    rt.find_triggers(diff)
    assert time.time() - start < 10


def test_root_holds_the_file_names_inside():
    d = tmp_repo()
    (d.parent / "outside-of-it.txt").write_text("one\n", encoding="utf-8")
    for name in ("../outside-of-it.txt", str(d.parent / "outside-of-it.txt")):
        code, out = lint_run(f"{name}:1 | Minor | a problem here | change it like this\n", "--root", str(d))
        assert code == 1 and "outside the project folder" in out, out
    assert lint_run("src/../src/app.py:1 | Minor | a problem here | change it like this\n", "--root", str(d))[0] == 0


def test_no_control_codes_on_the_screen():
    f = pathlib.Path(tempfile.mkdtemp()) / "c.diff"
    f.write_text("--- a/x.js\n+++ b/x.js\n@@ -0,0 +1 @@\n+app.get('/admin/\x1b[2J​/x', f)\n", encoding="utf-8")
    out = io.StringIO()
    rt.main(["triggers", str(f)], out)
    assert "/admin/" in out.getvalue() and "\x1b" not in out.getvalue() and "​" not in out.getvalue()
