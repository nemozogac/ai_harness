"""공통 hook 엔진. 사용법: python hk.py <pre_bash|pre_edit|post_edit>

프로젝트마다 다른 값(보호 경로, 검사 명령, 소스 확장자)은 가장 가까운 상위 폴더의
.claude/harness.json에서 읽는다. 그래서 세션을 상위 폴더에서 열어도 하위 프로젝트 설정이 적용된다.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

ALLOWLIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "allowlist.json")
DEFAULT_ALLOWLIST = {"accounts": {"allow": ["nemozogac"], "deny": []}, "apps": {"deny": [], "ask": []}}
DEFAULT_SOURCE_EXT = ["py", "js", "ts", "html", "css", "bat", "gd", "tscn", "tres", "gdshader", "c", "cc", "cpp", "h", "hpp"]
DEFAULT_COMMENT_EXT = ["py", "js", "ts", "gd"]
VENV_PYTHON = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
READ_ONLY_CMDS = ("git status", "git diff", "git log", "git show", "git -c safe.directory=* status", "git -c safe.directory=* diff",
                  "git -c safe.directory=* log", "ls", "pwd", "cat ", "echo ", "type ", "dir", "Get-ChildItem", "Get-Content", "Get-Process")
GIT = r"\bgit\s+(?:(?:-[Cc]\s+\S+|--\S+)\s+)*"  # git -C dir, git -c k=v 처럼 앞에 낀 옵션


def out(obj):
    print(json.dumps(obj, ensure_ascii=False))
    sys.exit(0)


def pre(decision, reason):
    out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason}})


def norm(p):
    return re.sub(r"[\\/]+", "/", p or "")


def find_project(start):
    """start에서 위로 올라가며 .claude/harness.json이 있는 폴더를 찾는다."""
    d = os.path.abspath(start or ".")
    if os.path.isfile(d):
        d = os.path.dirname(d)
    while True:
        cfg = os.path.join(d, ".claude", "harness.json")
        if os.path.isfile(cfg):
            with open(cfg, encoding="utf-8") as f:
                return d, json.load(f)
        parent = os.path.dirname(d)
        if parent == d:
            return None, {}
        d = parent


def state_path(root, name):
    base = os.path.join(root, ".claude", "state") if root else os.path.join(os.path.expanduser("~"), ".claude", "state")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, name)


def remote_owner(cwd, remote):
    try:
        r = subprocess.run(["git", "-C", cwd, "remote", "get-url", remote], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"github\.com[:/]([^/]+)/", r.stdout)
    return m.group(1) if m else ("" if r.returncode == 0 else None)


def run_extra(mode, root, cfg, raw):
    """프로젝트 고유 hook(harness.json의 extra_hooks)을 같은 입력으로 돌린다. 먼저 결정을 낸 것이 이긴다."""
    for script in cfg.get("extra_hooks", {}).get(mode, []):
        try:
            r = subprocess.run([sys.executable, os.path.join(root, script)], input=raw, capture_output=True, cwd=root,
                               env=dict(os.environ, CLAUDE_PROJECT_DIR=root, PYTHONUTF8="1"), timeout=60)
        except (OSError, subprocess.TimeoutExpired) as e:
            pre("ask", "프로젝트 hook %s을 돌리지 못했다 (%s). 사용자에게 확인한다." % (script, e))
        text = r.stdout.decode("utf-8", "replace").strip()
        if text:
            print(text)
            sys.exit(0)
        if r.returncode == 2:  # hook 규약: 종료 코드 2는 차단, 이유는 stderr
            sys.stderr.write(r.stderr.decode("utf-8", "replace"))
            sys.exit(2)


def load_allowlist():
    """계정·앱 허용 목록. 파일이 없거나 깨졌으면 기본값(nemozogac만 허용)을 쓴다.
    이 PC에만 둘 값은 allowlist.local.json에 쓴다 (install.py가 덮어쓰지 않는다. 예: 회사 PC에서 accounts.allow를 비움)."""
    try:
        with open(ALLOWLIST, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    out = {k: dict(DEFAULT_ALLOWLIST[k], **data.get(k, {})) for k in DEFAULT_ALLOWLIST}
    local = ALLOWLIST.replace(".json", ".local.json")
    if os.path.exists(local):
        try:
            with open(local, encoding="utf-8") as f:
                extra = json.load(f)
        except ValueError:
            pre("deny", "allowlist.local.json이 깨졌다. 고치기 전에는 막는다.")
        out = {k: dict(out[k], **extra.get(k, {})) for k in out}
    return out


def account_ok(owner, accounts):
    o = owner.lower()
    return o in {a.lower() for a in accounts["allow"]} and o not in {a.lower() for a in accounts["deny"]}


def app_guard(cmd, apps):
    """허용 목록의 apps.deny/ask에 적힌 프로그램을 명령으로 실행하면 막거나 묻는다."""
    names = {os.path.splitext(os.path.basename(t))[0].lower() for t in re.findall(r"(?:^|[;&|(]\s*)([^\s;&|()]+)", cmd)}
    for decision in ("deny", "ask"):
        hit = sorted(names & {a.lower() for a in apps[decision]})
        if hit:
            pre(decision, "허용 목록(~/.claude/hooks/allowlist.json)의 apps.%s에 있는 프로그램이다: %s" % (decision, ", ".join(hit)))


def git_guard(cmd, cwd, accounts):
    rules = [
        (GIT + r"push\b[^\n;&|]*(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)", "강제 푸시는 원격 이력을 지운다."),
        (GIT + r"push\b[^\n;&|]*(\s--delete\b|\s-d\b|\s:\S)", "원격 브랜치·태그 지우기다."),
        (GIT + r"tag\b[^\n;&|]*(\s-d\b|\s--delete\b|\s-f\b|\s--force\b)", "태그는 버전 기록이라 지우거나 옮기지 않는다."),
    ]
    for rx, why in rules:
        if re.search(rx, cmd):
            pre("deny", why + " 필요하면 사용자가 직접 한다.")
    g = re.search(r"\bgh\s+(pr|issue|release|repo)\s+(create|merge|edit|close|comment|review|delete|reopen|ready)\b([^\n;&|]*)", cmd)
    if g:
        r = re.search(r"(?:-R|--repo)[\s=]+(?:https://github\.com/)?([^/\s]+)/", g.group(3))
        owner = r.group(1) if r else remote_owner(cwd, "origin")
        if owner is not None and not account_ok(owner, accounts):
            pre("deny", "gh %s %s는 최종 반영이다. %s 계정은 허용 목록에 없어서 사람이 직접 한다 (전역 절대 규칙 8)." % (g.group(1), g.group(2), owner or "GitHub 밖"))
    m = re.search(GIT + r"(commit|push|merge|rebase)\b([^\n;&|]*)", cmd)
    if not m:
        return
    c = re.search(r"\bgit\s+-C\s+(\"[^\"]+\"|\S+)", cmd)
    where = c.group(1).strip('"') if c else cwd
    args = [a for a in m.group(2).split() if not a.startswith("-")]
    remote = args[0] if m.group(1) == "push" and args else "origin"
    owner = remote_owner(where, remote)
    if owner and not account_ok(owner, accounts):
        pre("deny", "이 레포의 원격(%s)은 %s 계정이고 허용 목록에 없다. 파일 수정까지만 하고 git %s는 사람이 직접 한다 (전역 절대 규칙 8)." % (remote, owner, m.group(1)))


def patch_guard(cmd, cfg):
    ext = "|".join(cfg.get("source_ext", DEFAULT_SOURCE_EXT))
    patterns = [r"\bsed\s+(-[A-Za-z]*i\b|--in-place)", r"\bperl\s+-[A-Za-z]*i", r"\bawk\b.*-i\s+inplace",
                r"(\.replace\(|re\.sub\().*(write_text|\.write\()", r"-replace.*(Set-Content|Out-File)"]
    if re.search(r"\.(%s)\b" % ext, cmd) and any(re.search(p, cmd, re.S) for p in patterns):
        pre("ask", "소스를 문자열 치환 스크립트로 고치려 한다. 기능은 소스에 직접 쓴다. 일괄 변경이 정말 필요한지 사용자에게 확인한다.")


def loop_guard(cmd, root, cfg):
    path = state_path(root, "last_command.txt")
    skip = tuple(cfg.get("loop_ignore", []))
    if cmd.startswith(READ_ONLY_CMDS) or (skip and any(s in cmd for s in skip)):
        return
    h = hashlib.sha1(cmd.encode("utf-8")).hexdigest()
    if os.path.exists(path) and open(path).read() == h:
        pre("deny", "고친 것 없이 같은 명령을 다시 실행하려 한다. 멈추고 시도한 것 / 결과 / 남은 가설을 보고한 뒤 사용자 판단을 받는다.")
    open(path, "w").write(h)


def protect_bash(cmd, cfg):
    """지우기·옮기기 명령이 보호 경로를 건드리면 묻는다."""
    if not re.search(r"\b(rm|rmdir|del|erase|rd|mv|move|ren|rename|Remove-Item|Move-Item|Rename-Item|Clear-Content|ri|mi)\b", cmd, re.I):
        return
    tokens = ["/" + norm(t) for t in re.split(r"[\s'\"`;|&()]+", cmd) if t]
    for pattern, reason in cfg.get("protect", {}).get("deny", []):
        if any(re.search(pattern, t, re.I) for t in tokens):
            pre("ask", "보호 경로를 지우거나 옮기려 한다. " + reason)


def protect(path, cfg):
    p = "/" + norm(path)
    for decision in ("deny", "ask"):
        for pattern, reason in cfg.get("protect", {}).get(decision, []):
            if re.search(pattern, p, re.I):
                pre(decision, reason)


def run_checks(path, root, cfg):
    rel = norm(os.path.relpath(path, root)) if root else norm(path)
    if rel.startswith(".claude/"):
        return None, ""
    for chk in cfg.get("checks", []):
        if not re.search(chk["match"], rel, re.I):
            continue
        venv = next((v for v in (os.path.join(root, d, *VENV_PYTHON) for d in ("venv", ".venv")) if os.path.exists(v)), sys.executable)
        steps = chk["cmd"] if isinstance(chk["cmd"][0], list) else [chk["cmd"]]
        text, code = "", 0
        for step in steps:
            cmd = [a.replace("{python}", venv).replace("{file}", path).replace("{root}", root) for a in step]
            try:
                r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   env=dict(os.environ, PYTHONUTF8="1"), timeout=chk.get("timeout", 120))
            except FileNotFoundError:
                return 0, "G1 건너뜀: 검사 명령을 찾지 못했다 (%s)." % cmd[0]
            text += r.stdout + r.stderr
            code = r.returncode or (1 if any(s in text for s in chk.get("fail_text", [])) else 0)
            if code:
                break
        return code, text + chk.get("hint", "") if code else chk.get("pass_msg", "G1 통과.")
    return None, ""


def after_edit(path, root, cfg, note):
    code, text = run_checks(path, root, cfg) if root else (None, "")
    if code is None:
        if note:
            out({"decision": "block", "reason": note})
        return
    state = state_path(root, "g1_fail.json")
    if code == 0:
        if os.path.exists(state):
            os.remove(state)
        if note:
            out({"decision": "block", "reason": text + "\n" + note})
        out({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})
    h = hashlib.sha1(text.encode("utf-8")).hexdigest()
    s = json.load(open(state)) if os.path.exists(state) else {"count": 0, "last": ""}
    count = s["count"] + 1
    if count >= 3 or s["last"] == h:
        os.remove(state) if os.path.exists(state) else None
        why = "같은 문제를 3번 고쳤는데도 G1이 실패했다" if count >= 3 else "같은 에러가 2번 반복됐다"
        out({"continue": False, "stopReason": "루프 한도: " + why + ". 시도한 것 / 결과 / 남은 가설을 보고하고 사용자 판단을 받는다.\n" + text[-1500:]})
    json.dump({"count": count, "last": h}, open(state, "w"))
    out({"decision": "block", "reason": "G1 실패. 다른 작업 전에 먼저 고친다.\n" + text[-2000:] + ("\n" + note if note else "")})


def comment_check(ti, cfg):
    path = ti.get("file_path", "")
    if not path.endswith(tuple("." + e for e in cfg.get("comment_ext", DEFAULT_COMMENT_EXT))):
        return ""
    text = ti.get("new_string") or ti.get("content") or ""  # 이번에 쓴 부분만 본다
    old = set((ti.get("old_string") or "").splitlines())
    emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    checks = [("구분선", r"^\s*(?:##?|//)\s*[=\-*#~_]{4,}"), ("단계 나레이션", r"^\s*(?:##?|//)\s*(step|단계)\s*\d+"),
              ("끝 표시", r"^\s*(?:##?|//)\s*end\s+(if|for|while|def|class|try|with|func)\b"),
              ("내용 없는 TODO", r"^\s*(?:##?|//)\s*TODO\b[\s:\-]*(improve|fix|clean ?up|refactor|개선|수정|정리)?\s*\.?$")]
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        if line in old or not line.lstrip().startswith(("#", "//")):
            continue
        found += ["%d번째 줄: %s" % (n, name) for name, rx in checks if re.match(rx, line, re.I)]
        if emoji.search(line):
            found.append("%d번째 줄: 장식 이모지" % n)
    if not found:
        return ""
    return ("방금 쓴 주석에 군더더기가 있다. 지우거나 의도·제약만 한 줄로 고친다 (rules/comments.md).\n" + "\n".join(found))


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows 기본 cp949로 나가면 이유가 깨진다
    sys.stderr.reconfigure(encoding="utf-8")
    mode = sys.argv[1]
    raw = sys.stdin.buffer.read()
    d = json.loads(raw.decode("utf-8"))
    ti = d.get("tool_input", {})
    cwd = d.get("cwd") or os.getcwd()
    path = ti.get("file_path") or ti.get("path") or ""
    root, cfg = find_project(path or cwd) if mode != "pre_bash" else find_project(cwd)
    if mode == "pre_bash":
        cmd = ti.get("command", "").strip()
        allow = load_allowlist()
        app_guard(cmd, allow["apps"])
        git_guard(cmd, cwd, allow["accounts"])
        patch_guard(cmd, cfg)
        protect_bash(cmd, cfg)
        if root:
            run_extra(mode, root, cfg, raw)
        loop_guard(cmd, root, cfg)
    elif mode == "pre_read":
        if root:
            run_extra(mode, root, cfg, raw)
    elif mode == "pre_edit":
        protect(path, cfg)
        if root:
            run_extra(mode, root, cfg, raw)
        last = state_path(root, "last_command.txt")
        if os.path.exists(last):
            os.remove(last)  # 파일을 고쳤으면 같은 명령을 다시 돌려도 된다
    elif mode == "post_edit":
        after_edit(path, root, cfg, comment_check(ti, cfg))


if __name__ == "__main__":
    main()
