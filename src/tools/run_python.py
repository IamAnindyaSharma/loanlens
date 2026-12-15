"""Tool: run Python for statistics and charts inside a macOS sandbox.

The code receives the variable `data` (whatever the caller passed in) and can
save files, such as charts, into its working folder.

Enforced by sandbox-exec: no network; no new processes; cannot read anything
under /Users except the Python environment and its own folder (so no .env, db/,
data/ or models/); can write only inside its own folder under reports/tool_runs/.
Enforced here: input size, 30-second timeout, output size, empty environment.

sandbox-exec is deprecated by Apple and exists only on macOS. If it is missing,
this tool refuses to run code rather than running it unprotected.
"""
import hashlib
import json
import pathlib
import subprocess
import sys

from common import ROOT, RUNS, Refusal, call

SANDBOX = pathlib.Path("/usr/bin/sandbox-exec")
VENV = ROOT / ".venv"
TIMEOUT_SECONDS = 30
MAX_CODE_CHARS = 20_000
MAX_DATA_BYTES = 1_000_000
MAX_OUTPUT_CHARS = 20_000

# Runs inside the sandbox. Limits file size and CPU time before the agent's code starts.
RUNNER = """
import json, resource, sys
resource.setrlimit(resource.RLIMIT_FSIZE, (20_000_000, 20_000_000))
resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
payload = json.load(sys.stdin)
exec(compile(payload["code"], "<agent code>", "exec"),
     {"__name__": "__main__", "data": payload["data"]})
"""


def _profile(run_dir):
    q = json.dumps  # quotes a path for the sandbox profile
    python_home = pathlib.Path(sys.base_prefix).resolve()
    return f"""(version 1)
(allow default)
(deny network*)
(deny process-fork)
(deny process-exec*)
(allow process-exec* (subpath {q(str(VENV))}) (subpath {q(str(python_home))})
                     (subpath {q(sys.base_prefix)}))
(deny mach-lookup)
(deny appleevent-send)
(deny file-write*)
(allow file-write* (subpath {q(str(run_dir))}) (literal "/dev/null"))
(deny file-read-data (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp")
                     (subpath "/private/var/folders") (subpath {q(str(ROOT))}))
(allow file-read-data (subpath {q(str(VENV))}) (subpath {q(str(run_dir))}))
"""


def run_python(code, data=None):
    def work(evidence_id):
        if not isinstance(code, str) or not code.strip():
            raise Refusal("code must be a non-empty string")
        if len(code) > MAX_CODE_CHARS:
            raise Refusal(f"code is longer than {MAX_CODE_CHARS:,} characters")
        try:
            payload = json.dumps({"code": code, "data": data}, allow_nan=False)
            data_bytes = len(json.dumps(data, allow_nan=False).encode())
        except (TypeError, ValueError):
            raise Refusal("data must be plain JSON values")
        if data_bytes > MAX_DATA_BYTES:
            raise Refusal(f"data is {data_bytes:,} bytes; the limit is {MAX_DATA_BYTES:,}")
        if not SANDBOX.exists():
            raise Refusal("The macOS sandbox is not available, so no code is run")

        run_dir = RUNS / evidence_id
        run_dir.mkdir(parents=True, exist_ok=False)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(run_dir), "TMPDIR": str(run_dir),
               "MPLCONFIGDIR": str(run_dir / ".mpl"), "MPLBACKEND": "Agg", "LANG": "en_US.UTF-8"}
        out_path, err_path = run_dir / ".stdout", run_dir / ".stderr"
        with open(out_path, "wb") as out, open(err_path, "wb") as err:
            try:
                done = subprocess.run(
                    [str(SANDBOX), "-p", _profile(run_dir),
                     str(VENV / "bin" / "python"), "-I", "-B", "-c", RUNNER],
                    input=payload.encode(), stdout=out, stderr=err, cwd=run_dir, env=env,
                    timeout=TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                raise Refusal(f"Code was stopped after {TIMEOUT_SECONDS} seconds")
        stdout = out_path.read_text(errors="replace")
        stderr = err_path.read_text(errors="replace")
        if done.returncode != 0:
            last = [line for line in stderr.strip().splitlines() if line.strip()]
            reason = last[-1][:400] if last else f"exit code {done.returncode}"
            raise Refusal(f"Code failed: {reason}")
        files = [{"name": p.name, "bytes": p.stat().st_size,
                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                 for p in sorted(run_dir.iterdir())
                 if p.is_file() and not p.is_symlink() and not p.name.startswith(".")]
        result = {"stdout": stdout[:MAX_OUTPUT_CHARS],
                  "stdout_truncated": len(stdout) > MAX_OUTPUT_CHARS,
                  "files": files, "output_dir": str(run_dir.relative_to(ROOT))}
        hashed = {"stdout": result["stdout"],
                  "files": [(f["name"], f["sha256"]) for f in files]}
        return result, hashed

    return call("python", {"code": code, "data": data}, work)
