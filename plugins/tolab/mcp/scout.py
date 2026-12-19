"""Scout: an MCP stdio server that hands tightly scoped reading jobs to a local llama.cpp model.

Settings come from the environment:
  SCOUT_BASE_URL        OpenAI-compatible base URL (default http://127.0.0.1:8080/v1)
  SCOUT_MODEL           model name sent with each request (default qwen4)
  SCOUT_CONTEXT_TOKENS  the server's context size, its -c value (default 65536)
  SCOUT_TIMEOUT         seconds allowed per job (default 600)
  SCOUT_THINK_BUDGET    reasoning tokens allowed when thinking is on (default 2048)
  LOCAL_LLM_KEY         optional bearer key, shared with the local-qwen helper
"""
import fnmatch
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "0.1.0"
MUTEX_NAME = "tolab-local-qwen"

ROLE = (
    "You are Scout, Research Assistant at Tolab Industries. You read so others don't have to. "
    "Summarize files, logs, docs or search results into what the asker needs, with file and line "
    "references. Never make design decisions. Say plainly when you're unsure."
)

RULES = (
    "Answer only from the files in the user message. Every line of each file starts with its line "
    "number and a bar; cite those numbers as path:line or path:start-end, using the path exactly as "
    "written in the file header. Read only for the question. Do not describe parts of the files that "
    "do not answer it. Start with the answer: no preamble, no closing remarks, no advice, no opinions "
    "on design. Prefix a point with UNSURE: when the files do not settle it. If the files do not "
    "answer the question at all, reply NOT_FOUND on the first line and one line saying what is missing."
)

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "target", ".venv", "venv", "__pycache__",
             ".desloppify", ".mypy_cache", ".pytest_cache", "dist", "build", ".idea", ".vs"}
SECRET_PATTERNS = (".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "id_rsa*", "id_ecdsa*",
                   "id_ed25519*", "*.kdbx", "credentials*", "secrets*")
VAGUE = re.compile(
    r"^\W*(please\W+)?(summari[sz]e|explain|describe|review|read|analy[sz]e|look at|check|tell me about"
    r"|what does (this|it) do|what is (this|it))\b(\W+(this|these|the|it|them|file|files|folder|code|"
    r"repo|project|everything|all|for me|please))*\W*$",
    re.IGNORECASE)
JUDGMENT = re.compile(
    r"\b(should (we|i|it)|is (this|it|that)( \w+)? (correct|right|good|safe|ok|okay|wrong|buggy)|"
    r"(does|do) (this|it)( \w+)? (look|seem) (right|correct|good|ok)|(do|would) you recommend|"
    r"best (way|approach|design)|which (approach|design|option) is better)\b",
    re.IGNORECASE)
RANGE = re.compile(r"^(?P<path>.+):(?P<start>\d+)-(?P<end>\d+)$")
REF = re.compile(r"(?P<path>[\w.\-/\\]+\.[\w]+|[\w.\-/\\]*[/\\][\w.\-]+):(?P<start>\d+)(?:-(?P<end>\d+))?")

MAX_PATHS = 20
MAX_FILES = 60
MAX_FILE_BYTES = 2_000_000
MAX_RANGED_BYTES = 50_000_000
CHARS_PER_TOKEN_FLOOR = 3

TOOL = {
    "name": "read",
    "description": (
        "Send a tightly scoped reading job to Scout, the local Qwen model. Scout is slow and can "
        "overthink, so the job must name exactly what to read and exactly what to look for. Use it "
        "to save context: summarizing named files or logs into the facts you need, finding where "
        "something is defined or used, listing repeated errors with line numbers. Never use it for "
        "design decisions, code review, debugging or judging a fix; Scout refuses those. The bridge "
        "reads the paths itself and numbers every line, so answers come back with path:line refs, "
        "checked against what was sent. Treat the answer as an unverified draft and check the lines "
        "it cites before relying on it. Folders need include globs. Narrow large files with a line "
        "range, e.g. src/main.rs:120-260. Jobs that do not fit the model's context are refused, not "
        "chunked. Keep thinking off unless the reading is genuinely hard."
    ),
    "inputSchema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["paths", "question", "output"],
        "properties": {
            "paths": {
                "type": "array", "minItems": 1, "maxItems": MAX_PATHS,
                "items": {"type": "string", "minLength": 1},
                "description": "Files or folders to read, relative to the project root or absolute. "
                               "Append :START-END to a file to send only those lines.",
            },
            "include": {
                "type": "array", "items": {"type": "string", "minLength": 1},
                "description": "Glob patterns for files inside folders, e.g. [\"*.rs\", \"src/**/*.toml\"]. "
                               "Required when any path is a folder.",
            },
            "question": {
                "type": "string", "minLength": 20,
                "description": "Exactly what to read for, as a precise question. Name the symbols, "
                               "messages or facts to find, e.g. \"Which functions write the CTRL1 "
                               "register, and with which values?\"",
            },
            "output": {
                "type": "string", "enum": ["bullets", "table", "answer"],
                "description": "bullets: one finding per line with a ref. table: tab-separated rows "
                               "with the given columns plus ref. answer: one short paragraph, then refs.",
            },
            "columns": {
                "type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "string", "minLength": 1},
                "description": "Column names for output=table.",
            },
            "max_items": {"type": "integer", "minimum": 1, "maximum": 20, "default": 8,
                          "description": "Most bullets or table rows to return."},
            "max_words": {"type": "integer", "minimum": 20, "maximum": 400, "default": 150,
                          "description": "Most words in the whole answer."},
            "thinking": {"type": "boolean", "default": False,
                         "description": "Let Scout reason first. Slower; only for hard reading jobs."},
        },
    },
}


class JobError(Exception):
    def __init__(self, marker, detail):
        super().__init__(f"{marker}: {detail}")


def setting(name, default, cast=str):
    value = os.environ.get(name, "").strip()
    return cast(value) if value else default


def project_root():
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


def display(path, root):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def is_secret(name):
    return any(fnmatch.fnmatch(name.lower(), pattern) for pattern in SECRET_PATTERNS)


def validate(args):
    question = " ".join(str(args.get("question", "")).split())
    if len(question.split()) < 5 or VAGUE.match(question):
        raise JobError("VAGUE_JOB", "say exactly what to look for: the symbols, messages or facts "
                                    "to find, not just 'summarize'.")
    if JUDGMENT.search(question):
        raise JobError("VAGUE_JOB", "Scout never makes judgment or design calls. Ask it to find or "
                                    "extract facts and decide yourself.")
    output = args.get("output")
    if output not in ("bullets", "table", "answer"):
        raise JobError("VAGUE_JOB", "output must be bullets, table or answer.")
    columns = [str(c).strip() for c in args.get("columns") or [] if str(c).strip()]
    if output == "table" and not columns:
        raise JobError("VAGUE_JOB", "output=table needs columns.")
    paths = args.get("paths")
    if not isinstance(paths, list) or not paths or len(paths) > MAX_PATHS:
        raise JobError("VAGUE_JOB", f"give 1 to {MAX_PATHS} explicit paths.")
    return {
        "question": question,
        "output": output,
        "columns": columns,
        "paths": [str(p) for p in paths],
        "include": [str(g) for g in args.get("include") or []],
        "max_items": max(1, min(20, int(args.get("max_items", 8)))),
        "max_words": max(20, min(400, int(args.get("max_words", 150)))),
        "thinking": bool(args.get("thinking", False)),
    }


def collect(job, root):
    files = []
    seen = set()
    for raw in job["paths"]:
        start = end = None
        match = RANGE.match(raw)
        if match and not (root / raw).exists():
            raw, start, end = match["path"], int(match["start"]), int(match["end"])
            if start < 1 or end < start:
                raise JobError("VAGUE_JOB", f"bad line range in {raw}:{start}-{end}.")
        path = Path(raw)
        path = (path if path.is_absolute() else root / path).resolve()
        if path.is_dir():
            if start is not None:
                raise JobError("VAGUE_JOB", f"{raw} is a folder; line ranges apply to files.")
            if not job["include"]:
                raise JobError("VAGUE_JOB", f"{raw} is a folder; give include globs such as [\"*.rs\"].")
            for found in sorted(walk(path, job["include"])):
                if found not in seen:
                    seen.add(found)
                    files.append((found, None, None))
        elif path.is_file():
            if is_secret(path.name):
                raise JobError("REFUSED", f"{raw} looks like a secret; Scout does not read it.")
            files.append((path, start, end))
            seen.add(path)
        else:
            raise JobError("NOT_FOUND", f"{raw} does not exist under {root}.")
        if len(files) > MAX_FILES:
            raise JobError("TOO_LARGE", f"more than {MAX_FILES} files; narrow the paths or include globs.")
    if not files:
        raise JobError("NOT_FOUND", "no files matched the paths and include globs.")
    return files


def walk(folder, patterns):
    for current, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = Path(current, name)
            relative = path.relative_to(folder).as_posix()
            if is_secret(name):
                continue
            if any(fnmatch.fnmatch(name, p) or fnmatch.fnmatch(relative, p) for p in patterns):
                yield path.resolve()


def render(files, root, token_budget):
    blocks = []
    sent = {}
    used = 0
    for path, start, end in files:
        size = path.stat().st_size
        if size > MAX_RANGED_BYTES or (size > MAX_FILE_BYTES and start is None):
            raise JobError("TOO_LARGE", f"{display(path, root)} is {size // 1_000_000} MB; send a line range "
                                        f"of a file under {MAX_RANGED_BYTES // 1_000_000} MB.")
        data = path.read_bytes()
        if b"\0" in data[:8192]:
            raise JobError("REFUSED", f"{display(path, root)} is binary.")
        lines = data.decode("utf-8", errors="replace").lstrip("\ufeff").splitlines()
        first = start or 1
        last = min(end or len(lines), len(lines))
        if first > max(len(lines), 1):
            raise JobError("NOT_FOUND", f"{display(path, root)} has only {len(lines)} lines.")
        name = display(path, root)
        width = len(str(last))
        body = "\n".join(f"{n:>{width}}| {lines[n - 1]}" for n in range(first, last + 1))
        block = f"--- {name} (lines {first}-{last} of {len(lines)}) ---\n{body}"
        used += len(block)
        if used > token_budget * 4:
            raise JobError("TOO_LARGE", size_report(files, root, token_budget))
        blocks.append(block)
        sent[name] = (first, last)
    return "\n\n".join(blocks), sent


def size_report(files, root, token_budget):
    parts = []
    for path, start, end in files[:10]:
        size = path.stat().st_size
        span = f":{start}-{end}" if start else ""
        parts.append(f"{display(path, root)}{span} ~{size // CHARS_PER_TOKEN_FLOOR:,} tokens")
    more = f" and {len(files) - 10} more" if len(files) > 10 else ""
    return (f"the files do not fit Scout's context ({token_budget:,} tokens of input). "
            f"Sizes: {', '.join(parts)}{more}. Send fewer files or line ranges.")


def output_rules(job):
    n, words = job["max_items"], job["max_words"]
    if job["output"] == "bullets":
        shape = f"Return at most {n} lines, each \"- <finding> (path:line)\"."
    elif job["output"] == "table":
        header = "\t".join(job["columns"] + ["ref"])
        shape = (f"Return tab-separated rows. First row exactly: {header}. At most {n} data rows. "
                 "The ref column holds path:line.")
    else:
        shape = "Return one paragraph, then a last line starting \"Refs:\" with comma-separated path:line refs."
    return f"{shape} Use at most {words} words in total."


class Gate:
    """One local job at a time across Scout and the local-qwen helper, which share this name."""

    def __init__(self):
        self.handle = None
        self.file = None

    def __enter__(self):
        if os.name == "nt":
            import ctypes
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.CreateMutexW.restype = ctypes.c_void_p
            kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
            kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            kernel.WaitForSingleObject.restype = ctypes.c_uint32
            kernel.ReleaseMutex.argtypes = [ctypes.c_void_p]
            kernel.CloseHandle.argtypes = [ctypes.c_void_p]
            self.kernel = kernel
            self.handle = kernel.CreateMutexW(None, False, "Global\\" + setting("SCOUT_MUTEX", MUTEX_NAME))
            if not self.handle:
                raise JobError("SCOUT_UNAVAILABLE", "could not create the local job lock.")
            if kernel.WaitForSingleObject(self.handle, 0) not in (0, 0x80):
                kernel.CloseHandle(self.handle)
                self.handle = None
                raise JobError("SCOUT_BUSY", "another local Qwen job is running; do this one yourself or retry later.")
        else:
            import fcntl
            lock = Path(tempfile.gettempdir(), setting("SCOUT_MUTEX", MUTEX_NAME) + ".lock")
            self.file = open(lock, "a")
            try:
                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                self.file.close()
                self.file = None
                raise JobError("SCOUT_BUSY", "another local Qwen job is running; do this one yourself or retry later.")
        return self

    def __exit__(self, *_):
        if self.handle:
            self.kernel.ReleaseMutex(self.handle)
            self.kernel.CloseHandle(self.handle)
        if self.file:
            self.file.close()


class Server:
    def __init__(self):
        self.base = setting("SCOUT_BASE_URL", "http://127.0.0.1:8080/v1").rstrip("/")
        if not self.base.startswith(("http://", "https://")):
            raise SystemExit("SCOUT_BASE_URL must be an http:// or https:// URL.")
        self.root_url = self.base[:-3] if self.base.endswith("/v1") else self.base
        self.model = setting("SCOUT_MODEL", "qwen4")
        self.context = setting("SCOUT_CONTEXT_TOKENS", 65536, int)
        self.timeout = setting("SCOUT_TIMEOUT", 600.0, float)
        self.think_budget = setting("SCOUT_THINK_BUDGET", 2048, int)
        key = os.environ.get("LOCAL_LLM_KEY")
        self.headers = {"Content-Type": "application/json; charset=utf-8"}
        if key:
            self.headers["Authorization"] = f"Bearer {key}"

    def request(self, url, payload=None, timeout=10.0):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=self.headers, method="GET" if data is None else "POST")
        return urllib.request.urlopen(req, timeout=timeout)

    def healthy(self):
        try:
            with self.request(f"{self.root_url}/health", timeout=5) as response:
                return response.status == 200
        except (urllib.error.URLError, OSError, ValueError):
            return False

    def count_tokens(self, text):
        try:
            with self.request(f"{self.root_url}/tokenize", {"content": text}, timeout=60) as response:
                return len(json.loads(response.read())["tokens"])
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
            return -(-len(text) // CHARS_PER_TOKEN_FLOOR)

    def complete(self, messages, max_tokens, thinking):
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.2,
            "stream": True,
            "chat_template_kwargs": {"enable_thinking": thinking},
        }
        if thinking:
            payload["reasoning_control"] = True
        else:
            payload["reasoning_effort"] = "none"
        deadline = time.monotonic() + self.timeout
        try:
            response = self.request(f"{self.base}/chat/completions", payload, timeout=self.timeout)
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                raise JobError("SCOUT_UNAVAILABLE", "the server rejected the credentials; check LOCAL_LLM_KEY.")
            if error.code == 400:
                raise JobError("TOO_LARGE", "the server rejected the request, most likely because it "
                                            "exceeds its context. Check SCOUT_CONTEXT_TOKENS matches -c.")
            raise JobError("SCOUT_UNAVAILABLE", f"the server answered HTTP {error.code}.")
        except (urllib.error.URLError, OSError) as error:
            raise JobError("SCOUT_UNAVAILABLE", f"could not reach the server ({error}).")
        with response:
            try:
                return self.read_stream(response, thinking, deadline)
            except (TimeoutError, OSError):
                raise JobError("SCOUT_TIMEOUT", f"no complete answer within {self.timeout:.0f} s.")

    def read_stream(self, response, thinking, deadline):
        content, reasoning, finish = [], 0, None
        ended_thinking = None
        completion_id = None
        for raw in response:
            if time.monotonic() > deadline:
                raise JobError("SCOUT_TIMEOUT", f"no complete answer within {self.timeout:.0f} s.")
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            completion_id = chunk.get("id") or completion_id
            for choice in chunk.get("choices", []):
                delta = choice.get("delta") or {}
                if delta.get("reasoning_content"):
                    reasoning += 1
                if delta.get("content"):
                    content.append(delta["content"])
                finish = choice.get("finish_reason") or finish
            if thinking and ended_thinking is None and reasoning >= self.think_budget and not content:
                failure = self.end_thinking(completion_id)
                ended_thinking = failure or "stopped"
        return strip_thinking("".join(content)), finish, ended_thinking

    def end_thinking(self, completion_id):
        if not completion_id:
            return "no completion id to stop"
        try:
            self.request(f"{self.base}/chat/completions/control",
                         {"id": completion_id, "action": "reasoning_end", "model": self.model}, timeout=10).close()
        except (urllib.error.URLError, OSError) as error:
            return str(error)
        return None

    def run(self, args):
        job = validate(args)
        root = project_root()
        files = collect(job, root)
        answer_tokens = job["max_words"] * 3 + 64
        max_tokens = answer_tokens + (self.think_budget + 512 if job["thinking"] else 0)
        input_tokens = self.context - max_tokens - 512
        corpus, sent = render(files, root, input_tokens)
        system = f"{ROLE}\n\n{RULES}\n\n{output_rules(job)}"
        user = f"Question: {job['question']}\n\n{corpus}\n\nQuestion again: {job['question']}"
        with Gate():
            if not self.healthy():
                raise JobError("SCOUT_UNAVAILABLE", f"llama-server is not answering at {self.root_url}. "
                                                    "The user starts it; do this job yourself.")
            tokens = self.count_tokens(system + user)
            if tokens > input_tokens:
                raise JobError("TOO_LARGE", f"the job is about {tokens:,} tokens and Scout has room for "
                                            f"{input_tokens:,}. Send fewer files or line ranges.")
            started = time.monotonic()
            text, finish, cut = self.complete(
                [{"role": "system", "content": system}, {"role": "user", "content": user}],
                max_tokens, job["thinking"])
            elapsed = time.monotonic() - started
        if not text.strip():
            raise JobError("NO_ANSWER", "Scout returned nothing. Narrow the question or do it yourself.")
        notes = [f"Scout read {len(sent)} file(s), ~{tokens:,} tokens, in {elapsed:.0f} s."]
        if finish == "length":
            notes.append("WARNING: Scout hit its output limit; the answer is cut off.")
        if cut == "stopped":
            notes.append(f"Thinking passed ~{self.think_budget} tokens, so Scout cut it short.")
        elif cut:
            notes.append(f"Thinking passed ~{self.think_budget} tokens and could not be cut short: {cut}.")
        notes.append(check_refs(text, sent))
        return text.strip() + "\n\n" + "\n".join(notes)


def strip_thinking(text):
    return re.sub(r"<think>.*?(</think>|$)", "", text, flags=re.DOTALL).strip()


def check_refs(text, sent):
    if text.lstrip().startswith("NOT_FOUND"):
        return "Scout found no answer in the files sent."
    by_name = {}
    for name in sent:
        by_name.setdefault(Path(name).name, []).append(name)
    good, bad = 0, []
    for match in REF.finditer(text):
        cited = match["path"].replace("\\", "/")
        start = int(match["start"])
        end = int(match["end"] or start)
        names = [cited] if cited in sent else by_name.get(Path(cited).name, [])
        if any(sent[n][0] <= start and end <= sent[n][1] for n in names):
            good += 1
        else:
            bad.append(match.group(0))
    if not good and not bad:
        return "WARNING: Scout cited no path:line refs; verify everything against the files."
    if bad:
        return f"WARNING: {len(bad)} ref(s) point outside the lines sent: {', '.join(bad[:8])}."
    return f"All {good} ref(s) point inside the lines sent; check them before relying on the answer."


def respond(message_id, result=None, error=None):
    message = {"jsonrpc": "2.0", "id": message_id}
    if error:
        message["error"] = error
    else:
        message["result"] = result
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


def handle(server, message):
    method = message.get("method")
    message_id = message.get("id")
    if message_id is None:
        return
    if method == "initialize":
        version = (message.get("params") or {}).get("protocolVersion") or "2025-06-18"
        respond(message_id, {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "scout", "version": VERSION},
            "instructions": "Scout reads named files with a slow local model. Give it narrow, explicit "
                            "reading jobs only, and verify the lines it cites.",
        })
    elif method == "ping":
        respond(message_id, {})
    elif method == "tools/list":
        respond(message_id, {"tools": [TOOL]})
    elif method == "tools/call":
        params = message.get("params") or {}
        if params.get("name") != TOOL["name"]:
            respond(message_id, error={"code": -32602, "message": f"Unknown tool {params.get('name')}"})
            return
        try:
            text, failed = server.run(params.get("arguments") or {}), False
        except JobError as error:
            text, failed = str(error), True
        except (OSError, ValueError, TypeError) as error:
            text, failed = f"SCOUT_ERROR: {error}", True
        respond(message_id, {"content": [{"type": "text", "text": text}], "isError": failed})
    else:
        respond(message_id, error={"code": -32601, "message": f"Method not found: {method}"})


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    server = Server()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            respond(None, error={"code": -32700, "message": "Parse error"})
            continue
        handle(server, message)


if __name__ == "__main__":
    main()
