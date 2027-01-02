"""First run: each script runs from a folder with no .crew/ setup files and returns a normal exit code."""
import contextlib
import importlib.util
import io
import os
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "code-reviewer-agent" / "scripts"
CASES = {
    "review_tools.py": lambda tmp: ['lint', _write(tmp, 'findings.txt', 'none\n')],
    "review_tools.py triggers": lambda tmp: ['triggers', _write(tmp, 'c.diff', DOCS)],
    "what_went_missing.py": lambda tmp: [_write(tmp, 'c.diff', DOCS), '--root', tmp],
}
DOCS = "--- a/README.md\n+++ b/README.md\n@@ -1 +1 @@\n-Hello\n+Hello there\n"


def _write(tmp, name, text):
    p = pathlib.Path(tmp, name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_first_run_with_no_crew_folder():
    for name, setup in CASES.items():
        spec = importlib.util.spec_from_file_location("first_run_" + name.split()[0][:-3], SCRIPTS / name.split()[0])
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            assert not pathlib.Path(tmp, ".crew").exists()
            old = os.getcwd()
            os.chdir(tmp)
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    try:
                        rc = mod.main(setup(tmp))
                    except SystemExit as e:
                        rc = e.code
            finally:
                os.chdir(old)
            assert (0 if rc is None else rc) == 0, (name, rc)
