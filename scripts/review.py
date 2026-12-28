"""Local learning, Agent experiments and reviews. Python 3.10+ standard library only."""
import argparse
import io
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from heapq import nsmallest
from itertools import islice
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT.with_name(ROOT.name + "-local")
TEMPLATE = ROOT / "assets" / "dashboard.html"
GOALS_TEMPLATE = ROOT / "examples" / "goals.example.md"
GOALS_LIMIT = 16 * 1024
ENTRY_LIMIT = 12 * 1024
LOG_LIMIT = 4 * 1024 * 1024
VIEW_LIMIT = 5 * 1024 * 1024
CHANGE_STATES = ("待判断", "观察中", "已采纳", "有效", "无效", "已拒绝")
REVISION_STATES = ("观察中", "有效", "无效")
STATES = {"practice": ("待练习", "再练习", "已验证", "已澄清"), "change": CHANGE_STATES, "agent": CHANGE_STATES}
PRACTICE_STATUS = {"again": "再练习", "hint": "再练习", "independent": "已验证", "transfer": "已验证",
                   "correction": "已澄清"}
ITEMS = {"practice": "learning", "change": "change", "agent": "agent"}
WEB_TYPES = ("learn", "agent", "change")
REQUEST_ID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.I)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys()
            and obj.keys() <= set(required) | set(optional),
            f"必填字段 {', '.join(required)}，可选字段 {', '.join(optional) or '无'}")


def short(value, limit=400):
    require(isinstance(value, str) and value.strip() and len(value) <= limit,
            f"文本须非空且不超过 {limit} 个字符")


def text_fields(obj, required, optional=()):
    fields(obj, required, optional)
    for name in required:
        short(obj[name])


def validate_learning(item):
    text_fields(item, ("topic", "insight", "question", "practice"), ("extension", "diagram", "decision"))
    if "decision" in item:
        decision = item["decision"]
        text_fields(decision, ("choice", "boundary"), ("project", "ref"))
        if "project" in decision:
            require(decision["project"] is not None, "没有确认项目时请省略 project")
            decision["project"] = project_alias(decision["project"])
        if "ref" in decision:
            short(decision["ref"])
            require("project" in decision, "引用复盘时请指定对应的项目别名")
    if "extension" in item:
        text_fields(item["extension"], ("concept", "explanation", "example"))
    if "diagram" in item:
        diagram = item["diagram"]
        fields(diagram, ("steps", "caption"))
        short(diagram["caption"])
        steps = diagram["steps"]
        require(isinstance(steps, list) and 2 <= len(steps) <= 5, "图解须有 2 至 5 步")
        for step in steps:
            short(step, 32)


def unique_tags(tags):
    require(isinstance(tags, list) and len(tags) <= 6, "每条记录最多 6 个标签")
    unique = {}
    for tag in tags:
        short(tag, 24)
        tag = tag.strip()
        unique.setdefault(tag.casefold(), tag)
    return list(unique.values())


def project_alias(value):
    if value is None:
        return None
    require(isinstance(value, str), "项目别名须为文本或 null")
    name = value.strip()
    short(name, 48)
    require(name.isprintable() and not re.search(
        r"(?i)[/\\@]|\b(?:\d{1,3}\.){3}\d{1,3}\b|(?:password|api[_-]?key|token|secret|密码|密钥)\s*[:=]", name
    ), "请使用脱敏的项目别名，无法归类时填 null")
    return name


def validate_metrics(metrics):
    require(isinstance(metrics, list) and len(metrics) <= 3, "每条记录最多 3 项指标")
    for metric in metrics:
        fields(metric, ("label", "before", "after", "unit"))
        short(metric["label"])
        short(metric["unit"])
        for name in ("before", "after"):
            n = metric[name]
            require(type(n) in (float, int) and 0 <= n <= sys.float_info.max, "指标必须为非负有限数值")


def instant(value):
    short(value)
    require(len(value) in (20, 25) and value[10] == "T", "时间格式应为 YYYY-MM-DDTHH:MM:SS±HH:MM 或 UTC 的 Z 格式")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None, "时间须带时区")
    return dt.astimezone(timezone.utc)


def key(row):
    return instant(row["at"]).strftime("%Y%m%dT%H%M%SZ")


def web_id(value):
    require(isinstance(value, str) and REQUEST_ID.fullmatch(value), "请求编号须为 UUID")
    return value.lower()


def validate(row, index, *, stored=False):
    optional = ("type", "learning", "change", "agent", "followups", "partial", "tags", "metrics", "result_projects")
    if isinstance(row, dict) and row.get("type") == "change":
        optional = ("type", "followups")
    fields(row, ("start", "at", "scope", "title", "results"),
           optional + ("request_id",) if stored else optional)
    if "request_id" in row:
        row["request_id"] = web_id(row["request_id"])
        require(row.get("type") in WEB_TYPES, "网页记录须为 learn、agent 或 change")
    require(row.get("type", "review") in ("review", *WEB_TYPES), "type 须为 review、learn、agent 或 change")
    require(type(row.get("partial", False)) is bool, "partial 必须为布尔值")
    results = row["results"]
    require(isinstance(results, list) and 1 <= len(results) <= 6, "请提供 1 至 6 项有依据的结果")
    for result in results:
        short(result)
    if "result_projects" in row:
        projects = row["result_projects"]
        require(row.get("type", "review") == "review", "仅工作复盘支持 result_projects")
        require(isinstance(projects, list) and len(projects) == len(results),
                "result_projects 必须与 results 逐项对应，未知项目用 null 占位")
        row["result_projects"] = [project_alias(name) for name in projects]
    if "tags" in row:
        row["tags"] = unique_tags(row["tags"])
    if "metrics" in row:
        validate_metrics(row["metrics"])
    end = instant(row["at"])
    require(instant(row["start"]) < end and end.microsecond == 0,
            "开始时间须早于截止时间，截止时间精确到秒")
    require(key(row) not in index, "该截止时间已保存，请勿重复提交")
    if index:
        last = index[next(reversed(index))]
        require(end > instant(last["at"]), "截止时间须晚于最近一条记录")
        content = ("results", "result_projects", "learning", "change", "agent", "metrics", "followups")
        require(any(row.get(k) != last.get(k) for k in content),
                "与上次记录内容相同，无需重复保存")
    short(row["title"])
    short(row["scope"])
    if "learning" in row:
        validate_learning(row["learning"])
        decision = row["learning"].get("decision")
        if decision:
            is_review = row.get("type", "review") == "review"
            require(is_review or row["type"] == "learn", "决策练习请写入工作复盘或个人学习")
            require(not (is_review and "ref" in decision), "复盘中的决策须对应本次工作")
            if "project" in decision:
                # Project tags alone cannot establish provenance across two reviews.
                source = row if is_review else index.get(decision.get("ref"), {})
                require(decision["project"] in source.get("result_projects", []),
                        "该复盘没有此项目的工作结果，请核对记录编号与项目别名")
    if "change" in row:
        text_fields(row["change"], ("observation", "action", "check"))
    if "agent" in row:
        text_fields(row["agent"], ("observation", "action", "check"), ("revises",))
    updates = row.get("followups", [])
    require(isinstance(updates, list) and len(updates) <= 6, "每次最多跟进 6 项")
    seen = set()
    for item in updates:
        text_fields(item, ("ref", "kind", "status", "evidence"), ("method",))
        ref, kind = item["ref"], item["kind"]
        require(kind in STATES and item["status"] in STATES[kind][1:], "未知跟进状态")
        if "method" in item:
            method = item["method"]
            require(kind == "practice" and isinstance(method, str) and PRACTICE_STATUS.get(method) == item["status"],
                    "练习方式和验证状态不一致")
        require(ref in index and ITEMS[kind] in index[ref], "引用的记录或对应事项不存在")
        require((ref, kind) not in seen, "同一次复盘请合并对同一事项的跟进")
        seen.add((ref, kind))
    if "revises" in row.get("agent", {}):
        parent = row["agent"]["revises"]
        short(parent)
        require(row.get("type") == "agent" and any(
            item["kind"] == "agent" and item["ref"] == parent and item["status"] in REVISION_STATES
            for item in updates
        ), "修订策略时须在同一条 agent 记录中跟进上一版的观察或复测结果")
    if row.get("type") == "change":
        require(len(results) == 1, "项目改进反馈只保留一条操作说明")
        require(updates and all(item["kind"] == "change" for item in updates),
                "项目改进反馈只能跟进已有的项目改进")
    for record_type, item_kind in (("learn", "practice"), ("agent", "agent")):
        if row.get("type") == record_type:
            require(ITEMS[item_kind] in row or any(i["kind"] == item_kind for i in updates),
                    f"{record_type} 记录须包含 {ITEMS[item_kind]} 或对应跟进")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def load_log(path):
    index = {}
    requests = set()
    if not path.exists():
        return index, 0
    with path.open("rb") as stream:
        # Measure the opened file, even if a concurrent writer replaces the path.
        size = os.fstat(stream.fileno()).st_size
        require(size <= LOG_LIMIT, "日志超出上限，请先检查文件")
        for n, line in enumerate(stream, 1):
            try:
                require(len(line) <= ENTRY_LIMIT, "记录过大")
                row = json.loads(line)
                validate(row, index, stored=True)
                if "request_id" in row:
                    require(row["request_id"] not in requests, "请求编号重复")
                    requests.add(row["request_id"])
                index[key(row)] = row
            except ValueError as exc:
                raise ValueError(f"日志第 {n} 行异常，保留原文件。{exc}") from exc
    return index, size


def read_log(path):
    return load_log(path)[0]


def latest_feedback(index):
    latest = {}
    for ref, row in index.items():
        for item in row.get("followups", []):
            latest[item["ref"], item["kind"]] = (ref, item)
    return latest


def current(index):
    statuses = {ref: {kind: STATES[kind][0] for kind, field in ITEMS.items() if field in row}
                for ref, row in index.items()}
    for (ref, kind), (_, item) in latest_feedback(index).items():
        statuses[ref][kind] = item["status"]
    return statuses


def dashboard_data(index, size, demo):
    statuses = current(index)
    rows = []
    for ref, row in index.items():
        item = dict(row, id=ref, state=statuses[ref])
        item.pop("request_id", None)
        rows.append(item)
    return {"rows": rows, "bytes": size, "limit": LOG_LIMIT, "demo": demo}


def snapshot(home: Path) -> dict:
    index, size = load_log(private_home(home) / "reviews.jsonl")
    return dashboard_data(index, size, False)


def page_parts(index, size, demo):
    template = TEMPLATE.read_text(encoding="utf-8")
    require(template.count("<!--DATA-->") == 1, "看板模板缺少数据位置")
    for extension in ("css", "js"):
        asset = TEMPLATE.with_name("decisions." + extension)
        marker = "/*" + asset.name + "*/"
        require(template.count(marker) == 1, "看板模板缺少决策练习组件")
        template = template.replace(marker, asset.read_text(encoding="utf-8"))
    head, tail = template.split("<!--DATA-->")
    yield head.encode()
    data = dashboard_data(index, size, demo)
    yield b'{"rows":['
    for i, row in enumerate(data.pop("rows")):
        if i:
            yield b","
        # A note may contain a closing HTML tag or template marker.
        yield encode(row).replace(b"<", br"\u003c")
    yield b"]," + encode(data)[1:]
    yield tail.encode()


def page(index, size, demo, *, check_only=False):
    # Web saves need the exact export size but do not write an offline snapshot.
    output = None if check_only else io.BytesIO()
    used = 0
    for part in page_parts(index, size, demo):
        used += len(part)
        require(used <= VIEW_LIMIT, "看板超过 5 MiB，请先精简记录")
        if output is not None:
            output.write(part)
    if output is not None:
        return output.getvalue()


def atomic(path, content):
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    name = Path(tmp.name)
    try:
        with tmp:
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def private_home(path: Path) -> Path:
    home = path.resolve()
    require(not home.is_relative_to(ROOT), "私人数据目录必须位于项目外")
    return home


def validate_goals(text: str) -> str:
    require(isinstance(text, str) and text.strip() and "\0" not in text, "目标须为非空 UTF-8 Markdown")
    require(len(text.encode("utf-8")) <= GOALS_LIMIT, "目标文件最多 16 KiB")
    return text


def read_goals(path: Path) -> str:
    require(path.suffix.lower() == ".md" and not path.is_symlink() and path.is_file(),
            "请提供现有的 Markdown 目标文件，尚未创建时请执行 init")
    with path.open("rb") as stream:
        raw = stream.read(GOALS_LIMIT + 1)
    require(len(raw) <= GOALS_LIMIT, "目标文件最多 16 KiB")
    return validate_goals(raw.decode("utf-8-sig").replace("\r\n", "\n"))


def portable_goals(path):
    text = read_goals(path)
    # Transfer only the selected Markdown. Reject common accidental pastes without echoing them.
    unsafe = (r"(?im)(?:[A-Z]:[\\/]|file://|\\\\[^\\\s]+\\|(?:^|\s)~?/[^/\s]+/|"
              r"-----BEGIN [^\n]*PRIVATE KEY|(?:password|api[_-]?key|token|secret|密码|密钥)\s*[:=]\s*\S|"
              r"\bbearer\s+\S+|<!doctype\s+html|<html\b|<script\b|^\s*\{.*\"results\"\s*:)")
    require(not re.search(unsafe, text), "目标中可能含凭据、路径、工作日志或网页。请只保留学习目标后重试")
    return text


def show_goals(path, topic):
    text = read_goals(path)
    if not topic:
        print(text.rstrip())
        return
    pattern = r"(?m)(?=^##[ \t]+)" if re.search(r"(?m)^##[ \t]+", text) else r"\n\s*\n"
    for section in re.split(pattern, text):
        if topic.casefold() in section.casefold():
            print(section.strip())


def transfer_goals(path, command, file):
    if command == "export":
        require(file.suffix.lower() == ".md" and not file.resolve().is_relative_to(ROOT),
                "请将目标导出至仓库外的新 .md 文件")
        text = portable_goals(path)
        with file.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        print(file)
        return
    text = portable_goals(file)
    if path.exists():
        existing = read_goals(path)
        if existing == text:
            print(path)
            return
        require(existing == read_goals(GOALS_TEMPLATE),
                "已有自定义目标，未覆盖。请手动合并或用 --home 选择新档案")
    atomic(path, text.encode("utf-8"))
    print(path)


def read_baseline(path):
    if not path.exists():
        return None
    require(path.stat().st_size <= 64, "起点文件格式错误")
    value = path.read_text(encoding="utf-8").strip()
    require(instant(value) <= datetime.now(timezone.utc), "起点不能在未来")
    return value


def set_baseline(home, index):
    path = home / "baseline.txt"
    timestamp = read_baseline(path)
    if timestamp is None:
        require(not index, "已有记录，不能重新设置复盘起点")
        timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
        with path.open("x", encoding="utf-8") as stream:
            stream.write(timestamp)
    return timestamp


@contextmanager
def locked(home, *, wait=0):
    home.mkdir(parents=True, exist_ok=True)
    lock = home / ".review.lock"
    deadline = time.monotonic() + wait
    while True:
        try:
            handle = lock.open("x")
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise ValueError("写入中。异常退出后须确认没有其他写入进程再移除 .review.lock") from None
            time.sleep(.05)
    try:
        handle.close()
        yield
    finally:
        lock.unlink(missing_ok=True)


def init(home: Path) -> Path:
    home = private_home(home)
    with locked(home):
        log = home / "reviews.jsonl"
        index = read_log(log)
        dashboard = home / "dashboard.html"
        html = page(index, log.stat().st_size if log.exists() else 0, False)
        profile = home / "goals.md"
        if not profile.exists():
            atomic(profile, read_goals(GOALS_TEMPLATE).encode("utf-8"))
        if not index:
            set_baseline(home, index)
        atomic(dashboard, html)
        return dashboard


def append_record(log, index, entry, *, request_id=None):
    """Caller holds the archive lock. Check both size budgets before replacing the log."""
    validate(entry, index)
    require(instant(entry["at"]) <= datetime.now(timezone.utc), "截止时间不能在未来")
    if request_id is not None:
        entry["request_id"] = request_id
    require(len(encode(entry)) + 1 <= ENTRY_LIMIT, "编码后的记录超过 12 KiB")
    updated = {**index, key(entry): entry}
    stream = io.BytesIO()
    for r in updated.values():
        stream.write(encode(r))
        stream.write(b"\n")
        require(stream.tell() <= LOG_LIMIT, "日志将超过 4 MiB，已停止写入并保留历史")
    content = stream.getvalue()
    html = page(updated, len(content), False, check_only=request_id is not None)
    if request_id is not None and not index:
        set_baseline(log.parent, index)
    atomic(log, content)
    return html, len(content)


def web_time(index):
    # Identifiers have one-second precision. Never allocate a future timestamp.
    now = datetime.now(timezone.utc)
    if index:
        last = instant(index[next(reversed(index))]["at"])
        require(last <= now, "最近记录晚于当前时间，请检查本机时间")
        wait = (last + timedelta(seconds=1) - now).total_seconds()
        if wait > 0:
            time.sleep(wait)
            now = datetime.now(timezone.utc)
    return now.astimezone().replace(microsecond=0)


def save_web(home: Path, request_id: str, entry: dict) -> str:
    """Persist a single web action. The live page refreshes via snapshot()."""
    home = private_home(home)
    request_id = web_id(request_id)
    require(isinstance(entry, dict) and entry.get("type") in WEB_TYPES,
            "网页记录须为 learn、agent 或 change")
    require(not {"start", "at", "request_id"}.intersection(entry), "时间和请求编号由服务端填写")
    with locked(home, wait=1.3):
        log = home / "reviews.jsonl"
        index = read_log(log)
        strategy = entry.get("agent")
        if isinstance(strategy, dict) and isinstance(strategy.get("revises"), str):
            # Use the original topic for a revision, including retries of the same form.
            parent = index.get(strategy["revises"], {})
            entry = dict(entry, tags=parent.get("tags") or ["策略复测"])
        for ref, row in reversed(index.items()):
            if row.get("request_id") == request_id:
                replay = dict(entry, start=row["start"], at=row["at"], request_id=request_id)
                if "tags" in replay:
                    replay["tags"] = unique_tags(replay["tags"])
                require(replay == row, "请求编号已用于其他内容")
                return ref
        end = web_time(index)
        row = dict(entry, start=(end - timedelta(seconds=1)).isoformat(), at=end.isoformat())
        append_record(log, index, row, request_id=request_id)
        return key(row)


def window(index, now, baseline=None):
    # Only complete reviews move the cursor, never follow-ups or partial reviews.
    end = now.isoformat(timespec="seconds")
    for row in reversed(index.values()):
        if row.get("type", "review") == "review" and not row.get("partial"):
            return (baseline if baseline and instant(baseline) > instant(row["at"]) else row["at"]), end
    if baseline:
        return baseline, end
    start = datetime.combine(now.date(), datetime.min.time()).astimezone()
    for row in index.values():
        if row.get("type", "review") == "review":
            start = min(start, instant(row["start"]).astimezone())
    return start.isoformat(timespec="seconds"), end


def report(home, index, log, dashboard):
    size = log.stat().st_size if log.exists() else 0
    view = dashboard.stat().st_size if dashboard.exists() else 0
    counts = Counter()
    by_kind = {kind: Counter() for kind in ITEMS}
    for entry in current(index).values():
        for kind, state in entry.items():
            counts[state] += 1
            by_kind[kind][state] += 1
    baseline = read_baseline(home / "baseline.txt")
    start, now = window(index, datetime.now().astimezone(), baseline)
    print(json.dumps({"home": str(home), "goals": (home / "goals.md").is_file(),
                      "count": len(index), "last": index[next(reversed(index))]["at"] if index else None,
                      "baseline": baseline, "start": start, "now": now,
                      "states": counts, "states_by_kind": by_kind,
                      "log_bytes": size, "log_limit": LOG_LIMIT,
                      "view_bytes": view, "view_limit": VIEW_LIMIT,
                      "warning": "接近上限，请规划归档" if size >= .8 * LOG_LIMIT or view >= .8 * VIEW_LIMIT else "",
                      "latest": [{"id": ref, "title": index[ref]["title"], "scope": index[ref]["scope"]}
                                 for ref in list(index)[-2:]]},
                     ensure_ascii=False, indent=2))


def words(value):
    if isinstance(value, str):
        yield value
    else:
        for item in value.values() if isinstance(value, dict) else value:
            yield from words(item)


def matching_items(index, query, recall, purpose):
    latest = latest_feedback(index)
    for ref, row in reversed(index.items()):
        tags = row.get("tags", [])
        projects = row.get("result_projects", [])
        common = (ref, row["scope"], row["title"], *tags)
        for kind, field in ITEMS.items():
            if field not in row:
                continue
            evidence_ref, update = latest.get((ref, kind), (None, {}))
            status = update.get("status", STATES[kind][0])
            if recall:
                if purpose == "work" and status == "已澄清":
                    continue
                if purpose == "learn" and kind != "practice":
                    continue
                if kind != "practice" and not (kind == "agent" and status in ("已采纳", "有效")):
                    continue
            elif status in ("已验证", "已澄清", "有效", "无效", "已拒绝"):
                continue
            detail = row[field]
            aliases = projects
            if "decision" in detail:
                decision = detail["decision"]
                assigned = decision.get("project")
                aliases = [assigned] if assigned else []
                source = index[decision["ref"]] if "ref" in decision else row
                if query and query != (assigned or "").casefold() and any(
                        query == name.casefold() for name in source.get("result_projects", []) if name):
                    continue
            if query and not any(query in word.casefold() for word in (*common, *filter(None, aliases), *words(detail))):
                continue
            hit = dict(ref=ref, kind=kind, status=status, scope=row["scope"], tags=tags,
                       detail=detail, evidence=update.get("evidence"), evidence_ref=evidence_ref)
            if "method" in update:
                hit["method"] = update["method"]
            if aliases:
                hit["result_projects"] = aliases
            yield hit


def search(index, query, recall, purpose=None):
    query = query.strip().casefold()
    if recall:
        require(query, "请提供要回顾的关键词")
    matches = matching_items(index, query, recall, purpose)
    if purpose == "work":
        # Newer practice notes must not displace tested strategies for the same topic.
        rank = {"有效": 0, "已采纳": 1, "已验证": 2}
        matches = nsmallest(3, matches, key=lambda hit: rank.get(hit["status"], 3))
    for hit in islice(matches, 3 if recall else 6):
        print(json.dumps(hit, ensure_ascii=False))


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--home", type=Path, default=HOME, help="仓库外的私人目录")
    sub = cli.add_subparsers(dest="action", required=True)
    for verb in ("status", "render", "demo"):
        sub.add_parser(verb)
    sub.add_parser("init", help="保留已有记录和目标，补齐私人档案并生成看板")
    goals = sub.add_parser("goals", help="查看、导入或导出私人目标").add_subparsers(dest="command")
    goals.add_parser("show").add_argument("topic", nargs="?", help="仅显示主题相关段落")
    for verb in ("export", "import"):
        goals.add_parser(verb).add_argument("file", type=Path, help="单份 Markdown 文件")
    sub.add_parser("baseline", help="空库首次设置复盘起点为当前时间")
    sub.add_parser("pending").add_argument("query", nargs="?", default="", help="项目别名、范围、标题、标签、知识点或记录编号")
    recall = sub.add_parser("recall", help="按项目别名或关键词回顾知识或已采纳、有效的 Agent 策略")
    recall.add_argument("query")
    recall.add_argument("--for", dest="purpose", choices=("work", "learn"), help="工作优先看策略，学习只看知识")
    sub.add_parser("add").add_argument("input", help="单条 UTF-8 JSON 文件，或 - 从标准输入读取")
    opts = cli.parse_args()
    home = private_home(opts.home)
    log = home / "reviews.jsonl"
    dashboard = home / "dashboard.html"
    profile = home / "goals.md"
    if opts.action == "init":
        dashboard = init(home)
        print(profile)
        print(dashboard)
        return
    if opts.action == "goals" and opts.command in (None, "show"):
        show_goals(profile, getattr(opts, "topic", None))
        return
    if opts.action in ("pending", "recall"):
        search(read_log(log), opts.query, opts.action == "recall", getattr(opts, "purpose", None))
        return
    if opts.action == "status":
        report(home, read_log(log), log, dashboard)
        return
    if opts.action == "demo":
        home.mkdir(parents=True, exist_ok=True)
        example = ROOT / "examples" / "demo.jsonl"
        dest = home / "demo.html"
        atomic(dest, page(read_log(example), example.stat().st_size, True))
        print(dest)
        return
    with locked(home):
        if opts.action == "goals":
            transfer_goals(profile, opts.command, opts.file)
            return
        index = read_log(log)
        if opts.action == "baseline":
            print(set_baseline(home, index))
            return
        if opts.action == "add":
            if opts.input == "-":
                raw = sys.stdin.buffer.read(ENTRY_LIMIT + 1)
            else:
                with Path(opts.input).open("rb") as stream:
                    raw = stream.read(ENTRY_LIMIT + 1)
            require(len(raw) <= ENTRY_LIMIT, "输入超出 12 KiB")
            entry = json.loads(raw.decode("utf-8-sig"))
            html, size = append_record(log, index, entry)
            print("已保存", key(entry))
        else:
            size = log.stat().st_size if log.exists() else 0
            html = page(index, size, False)
        try:
            atomic(dashboard, html)
        except OSError as exc:
            raise OSError("看板刷新失败，请用 status 核对日志后运行 render") from exc
        print(dashboard)
        if size >= LOG_LIMIT * .8 or len(html) >= VIEW_LIMIT * .8:
            print("接近容量上限，请规划归档")


if __name__ == "__main__":
    try:
        run()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
