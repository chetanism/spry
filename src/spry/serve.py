# ---------------------------------------------------------------- view / hooks

VIEWS = (("BACKLOG.md", "backlog", backlog_block), ("COVERAGE.md", "coverage", coverage_block),
         ("DONE.md", "done", done_block))
HOOK_MARK = "# spry: refresh .spry/view/"


def view(project: Project, since: str | None = None) -> list:
    """Write the backlog, coverage and done pages for this working tree to `.spry/view/`, never committed.

    With `since` (a git hook passes the commit it came from), only when the plan or a test file
    changed since then, or no view exists yet. Returns the files written."""
    folder = os.path.join(project.root, ".spry", "view")
    if since and all(os.path.isfile(native(os.path.join(folder, name))) for name, _, _ in VIEWS):
        diff = git(project.root, "diff", "--relative", "--name-only", since, "HEAD", "--", ".")
        globs = project._test_globs()
        paths = [p for p in diff.stdout.split("\n") if p]
        if diff.returncode == 0 and not any(p.startswith("spry/") or any(g.match(p) for g in globs) for p in paths):
            return []
    os.makedirs(native(folder), exist_ok=True)
    stamp = f"> Local view of this working tree, written {time.strftime('%Y-%m-%d %H:%M')} by `spry plan backlog --write`. Not committed."
    written = []
    for name, block, make in VIEWS:
        target = os.path.join(folder, name)
        content = make(project, target)
        if block == "backlog":
            content = backlog_times(project, content)   # this clone's hint: in the local page only
        source = os.path.join(project.spry, name)
        frame = read(source) if os.path.isfile(native(source)) else f"# {name[:-3].title()}\n\n<!-- spry:{block} -->\n<!-- /spry:{block} -->\n"
        text = replace_block(frame, block, content) or frame
        text = re.sub(r"^(# .*)$", lambda m: m.group(1) + "\n\n" + stamp, text, count=1, flags=re.M)
        write(target, text)
        written.append(project.rel(target))
    return written


def hooks(project: Project, remove: bool = False) -> list:
    """Install (or remove) git hooks that run `spry view --since` after a checkout or a pull.
    A hook spry did not write is never touched: the line to add is reported instead."""
    found = git(project.root, "rev-parse", "--git-path", "hooks")
    prefix = git(project.root, "rev-parse", "--show-prefix")
    if found.returncode != 0:
        raise SystemExit("not a git repository — hooks need one")
    folder = os.path.join(project.root, found.stdout.strip())
    prefix = prefix.stdout.strip()
    tool, config = shlex.quote(prefix + "spry/tool/spry.py"), shlex.quote(prefix + "spry/spry.config.json")
    run = (f"[ -f {config} ] && [ -f {tool} ] && command -v python3 >/dev/null 2>&1 || exit 0\n"
           f"python3 {tool} --root {shlex.quote(prefix or '.')} view --since \"$since\" || true\n")
    scripts = {"post-checkout": '[ "$3" = 1 ] || exit 0\nsince="$1"\n', "post-merge": "since=ORIG_HEAD\n"}
    out = []
    for name, head in scripts.items():
        path = os.path.join(folder, name)
        ours = os.path.isfile(native(path)) and HOOK_MARK in read(path)
        text = (f"#!/bin/sh\n{HOOK_MARK} when the plan or a test changed. "
                f"Remove: python3 {tool} hooks --remove\n{head}{run}")
        if remove:
            if ours and read(path).strip() != text.strip():
                out.append(f"kept: {name} is not as spry writes it now — take spry's lines out by hand if it holds any of yours, else delete it: {path}")
            elif ours:
                os.remove(native(path))
                out.append(f"removed: {name}")
            continue
        if os.path.isfile(native(path)) and not ours:
            out.append(f"kept: {name} is not spry's — add to it: python3 {tool} view --since <previous commit>")
            continue
        os.makedirs(native(folder), exist_ok=True)
        write(path, text)
        os.chmod(path, 0o755)
        out.append(f"wrote: {name}")
    return out


# ---------------------------------------------------------------- serve

SERVE_PORT = 8765
SERVE_STALE = 1.0  # seconds a read of the plan answers pages before the next request reads it again
SERVE_RAW = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml"}
SAFE_ATTRS = {"href", "src", "alt", "title", "open", "colspan", "rowspan", "align", "width", "height"}
LIST_ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])( +|$)(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
RULE = re.compile(r"^ {0,3}([-*_])( *\1){2,} *$")


def safe_url(url: str) -> str:
    """A link target, or `#` for a scheme a page should never follow (`javascript:` …)."""
    url = url.strip()
    probe = re.sub(r"[\x00-\x20\x7f]", "", url)  # browsers drop these inside a URL: `java\tscript:` runs
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", probe) and not re.match(r"^(https?|mailto):", probe, re.I):
        return "#"
    return url if probe == url else re.sub(r"[\x00-\x1f\x7f]", "", url)


def serve_href(project: Project, path: str) -> str:
    """The URL of a file under the project, quoted: a `#`, `?` or `%` in a name stays part of it."""
    import html
    from urllib.parse import quote
    return html.escape("/" + quote(project.rel(path)))


def heading_slug(text: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to `-`."""
    text = re.sub(r"<[^>]*>|[`*_~]|\[([^\]]*)\]\([^)]*\)", r"\1", text).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text))


def md_inline(text: str, keep: list | None = None) -> str:
    """One paragraph's Markdown to HTML: code, links, images, emphasis, and the raw tags GitHub
    allows (HTML_TAGS, safe attributes only). Everything else is escaped — `<n>` stays text."""
    import html
    nested = keep is not None
    keep = [] if keep is None else keep  # shared with the call for a link's text, which holds its placeholders
    if not nested:
        text = text.replace("\x00", "\ufffd")  # \x00 marks a placeholder below

    def stash(s: str) -> str:
        keep.append(s)
        return f"\x00{len(keep) - 1}\x00"

    def tag(m):
        name = m.group(2).lower()
        if name not in HTML_TAGS:
            return m.group(0)
        if m.group(1):
            return stash(f"</{name}>")
        attrs = ""
        for key, value in re.findall(r"([a-zA-Z-]+)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", m.group(3)):
            key, value = key.lower(), value.strip("\"'")
            if key in SAFE_ATTRS:
                value = safe_url(value) if key in ("href", "src") else value
                attrs += f' {key}="{html.escape(value)}"'
        if re.search(r"\bopen\b(?!\s*=)", m.group(3)) and name == "details":
            attrs += " open"
        return stash(f"<{name}{attrs}>")

    def link(m):
        return stash(f'<a href="{html.escape(safe_url(m.group(2)))}">{md_inline(m.group(1), keep)}</a>')

    def image(m):
        return stash(f'<img src="{html.escape(safe_url(m.group(2)))}" alt="{html.escape(m.group(1))}">')

    def bare(m):
        return stash(f'<a href="{html.escape(m.group(1))}">{html.escape(m.group(1))}</a>')

    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(`+)(.+?)\1", lambda m: stash("<code>" + html.escape(m.group(2).strip()) + "</code>"), text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~<>])", lambda m: stash(html.escape(m.group(1))), text)
    text = re.sub(r"<(https?://[^\s>]+)>", lambda m: bare(m), text)
    text = re.sub(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)((?:\s[^<>]*)?)/?>", tag, text)
    text = re.sub(r"!\[([^\]]*)\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)", image, text)
    text = re.sub(r"\[([^\]]+)\]\(<?([^)\s>]*)>?(?:\s+\"[^\"]*\")?\)", link, text)
    text = re.sub(r"(?<![\w/\"'=])(https?://[^\s<>\x00]*[^\s<>\x00.,;:!?)\]'\"])", bare, text)
    text = html.escape(text, quote=False)
    if len(text) < 20_000:  # the emphasis patterns are quadratic: a pathological paragraph stays plain
        text = re.sub(r"\*\*(?!\s)(.+?)(?<!\s)\*\*|(?<!\w)__(?!\s)(.+?)(?<!\s)__(?!\w)",
                      lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])|(?<!\w)_(?![\s_])(.+?)(?<![\s_])_(?!\w)",
                      lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)
        text = re.sub(r"~~(?!\s)(.+?)(?<!\s)~~", r"<del>\1</del>", text)
    text = re.sub(r"(?: {2,}|\\)\n", "<br>\n", text)
    if nested:
        return text
    restore = re.compile(r"\x00(\d+)\x00")
    for _ in range(3):  # a link's text holds placeholders of its own: two rounds, and one to spare
        text = restore.sub(lambda m: keep[int(m.group(1))], text)
    return text


def table_cells(line: str) -> list:
    """A table row's cells: split on `|`, but not on `\\|` or inside `code`."""
    cells, cell, code = [], "", False
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and s[i + 1:i + 2] == "|":
            cell, i = cell + "|", i + 2
            continue
        if c == "`":
            code = not code
        if c == "|" and not code:
            cells.append(cell.strip())
            cell = ""
        else:
            cell += c
        i += 1
    return cells + [cell.strip()]


def starts_block(lines: list, i: int) -> bool:
    """Does line `i` begin a block other than a paragraph or a list?"""
    s = lines[i].strip()
    return bool(FENCE.match(lines[i]) or HEADING.match(s) or RULE.match(lines[i]) or s.startswith((">", "<!--"))
                or ("|" in s and i + 1 < len(lines) and "-" in lines[i + 1] and TABLE_SEP.match(lines[i + 1])))


GHERKIN_KEYWORD = re.compile(r"^(\s*)(Feature:|Rule:|Background:|Scenario Outline:|Scenario Template:|Scenario:|Examples:|"
                             r"Example:|Scenarios:|Given\b|When\b|Then\b|And\b|But\b|\*)")


def gherkin_html(lines: list) -> str:
    """A Gherkin block, escaped, its keywords, quoted values, table bars and comments marked."""
    import html
    out = []
    for line in (line.rstrip("\r") for line in lines):   # a CRLF file, as a Windows checkout writes it
        if line.lstrip().startswith("#"):
            out.append(f'<span class="gc">{html.escape(line)}</span>')
            continue
        m = GHERKIN_KEYWORD.match(line)
        head, rest = (m.group(1) + f'<span class="gk">{html.escape(m.group(2))}</span>', line[m.end():]) if m else ("", line)
        rest = re.sub(r"&quot;.*?&quot;|\|", lambda q: f'<span class="gp">|</span>' if q.group(0) == "|"
                      else f'<span class="gs">{q.group(0)}</span>', html.escape(rest))
        out.append(head + rest)
    return "\n".join(out)


def md_html(text: str, slugs: dict | None = None, tight: bool = False) -> str:
    """Markdown to HTML, standard library only: what spry's documents use — headings, paragraphs,
    lists (nested, tasks), tables, quotes, code fences, rules, and the raw tags GitHub allows.
    HTML comments, spry's markers among them, are dropped."""
    import html
    slugs = {} if slugs is None else slugs
    lines = [re.sub(r"^\s+", lambda m: m.group(0).expandtabs(4), line) for line in text.split("\n")]
    out, i, n = [], 0, len(lines)
    while i < n:
        line, s = lines[i], lines[i].strip()
        if not s:
            i += 1
            continue
        fence = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            mark, indent = fence.group(1), len(line) - len(line.lstrip())
            lang = s[len(mark):].strip().split()[0] if s[len(mark):].strip() else ""
            close = re.compile(r"^\s*" + re.escape(mark[0]) + "{" + str(len(mark)) + r",}\s*$")
            body, i = [], i + 1
            while i < n and not close.match(lines[i]):
                body.append(lines[i][indent:] if not lines[i][:indent].strip() else lines[i])
                i += 1
            i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            code = gherkin_html(body) if lang.lower() == "gherkin" else html.escape(chr(10).join(body))
            out.append(f"<pre><code{cls}>{code}</code></pre>")
            continue
        if s.startswith("<!--"):
            while i < n and "-->" not in lines[i]:
                i += 1
            rest = lines[i].split("-->", 1)[1].strip() if i < n else ""
            if rest:
                out.append(md_inline(rest))
            i += 1
            continue
        heading = HEADING.match(s)
        if heading:
            level, title = len(heading.group(1)), heading.group(2)
            slug = base = heading_slug(title)
            if base in slugs:
                slugs[base] += 1
                slug = f"{base}-{slugs[base]}"
            else:
                slugs[base] = 0
            out.append(f'<h{level} id="{html.escape(slug)}">{md_inline(title)}</h{level}>')
            i += 1
            continue
        if RULE.match(line):
            out.append("<hr>")
            i += 1
            continue
        if "|" in s and i + 1 < n and "-" in lines[i + 1] and TABLE_SEP.match(lines[i + 1]):
            aligns = []
            for cell in table_cells(lines[i + 1]):
                left, right = cell.startswith(":"), cell.endswith(":")
                aligns.append("center" if left and right else "right" if right else "left" if left else "")
            head = table_cells(line)
            rows, i = [], i + 2
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(table_cells(lines[i]))
                i += 1

            def cells(row, tag):
                row = (row + [""] * len(head))[:len(head)]
                return "".join(f"<{tag}" + (f' style="text-align:{aligns[k]}"' if k < len(aligns) and aligns[k] else "")
                               + f">{md_inline(c)}</{tag}>" for k, c in enumerate(row))
            body = "".join(f"<tr>{cells(r, 'td')}</tr>" for r in rows)
            out.append(f"<div class=\"table\"><table><thead><tr>{cells(head, 'th')}</tr></thead><tbody>{body}</tbody></table></div>")
            continue
        if s.startswith(">"):
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^\s*> ?", "", lines[i]))
                i += 1
            out.append(f"<blockquote>{md_html(chr(10).join(quote), slugs)}</blockquote>")
            continue
        item = LIST_ITEM.match(line)
        if item:
            depth, ordered = len(item.group(1)), item.group(2)[0].isdigit()
            start = int(item.group(2)[:-1]) if ordered else 1
            entries, loose = [], False
            while i < n:
                item = LIST_ITEM.match(lines[i])
                if not item or len(item.group(1)) != depth or item.group(2)[0].isdigit() != ordered or RULE.match(lines[i]):
                    break
                inner = depth + len(item.group(2)) + (len(item.group(3)) if item.group(4) else 1)
                body, i = [item.group(4)], i + 1
                while i < n:
                    if not lines[i].strip():
                        j = i
                        while j < n and not lines[j].strip():
                            j += 1
                        if j < n and len(lines[j]) - len(lines[j].lstrip()) > depth:
                            if not LIST_ITEM.match(lines[j]):
                                loose = True
                            body += [""] * (j - i)
                            i = j
                            continue
                        break
                    indent = len(lines[i]) - len(lines[i].lstrip())
                    if indent > depth:
                        body.append(lines[i][min(indent, inner):])
                    elif LIST_ITEM.match(lines[i]) or starts_block(lines, i):
                        break
                    else:
                        body.append(lines[i].strip())
                    i += 1
                entries.append(body)
                j = i
                while j < n and not lines[j].strip():
                    j += 1
                after = LIST_ITEM.match(lines[j]) if j < n else None
                if j > i and after and len(after.group(1)) == depth and after.group(2)[0].isdigit() == ordered:
                    loose, i = True, j
            parts = []
            for body in entries:
                box = re.match(r"^\[([ xX])\] ", body[0])
                if box:
                    body = [body[0][4:]] + body[1:]
                content = md_html("\n".join(body), slugs, tight=not loose)
                if box:
                    checked = " checked" if box.group(1) != " " else ""
                    parts.append(f'<li class="task"><input type="checkbox" disabled{checked}> {content}</li>')
                else:
                    parts.append(f"<li>{content}</li>")
            tag = "ol" if ordered else "ul"
            first = f' start="{start}"' if ordered and start != 1 else ""
            out.append(f"<{tag}{first}>{''.join(parts)}</{tag}>")
            continue
        if re.match(r"^</?([a-zA-Z][a-zA-Z0-9]*)", s) and re.match(r"^</?([a-zA-Z][a-zA-Z0-9]*)", s).group(1).lower() in HTML_TAGS:
            out.append(md_inline(s))
            i += 1
            continue
        para = []
        while i < n and lines[i].strip() and not starts_block(lines, i) and not (para and LIST_ITEM.match(lines[i])):
            para.append(lines[i].strip() if not lines[i].endswith("  ") else lines[i].lstrip())
            i += 1
        text_html = md_inline("\n".join(para))
        out.append(text_html if tight else f"<p>{text_html}</p>")
    return "\n".join(out)


def github_url(root: str) -> str | None:
    """https://github.com/<owner>/<repo> from the `origin` remote, for PR, issue and branch links."""
    done = git(root, "remote", "get-url", REMOTE)
    m = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", done.stdout.strip()) if done.returncode == 0 else None
    return f"https://github.com/{m.group(1)}/{m.group(2)}" if m else None


def serve_short(project: Project, item: Item) -> str:
    """A tree row's count: a slice's state, or done/total of what the item counts."""
    if item.type == "slice":
        return "done" if project.done(item) else item.state
    kind = project.child_level(item.type)
    kids = project.counted(item, kind) if kind else []
    return f"{sum(map(project.done, kids))}/{len(kids)}" if kids else ""


def serve_mark(project: Project, item: Item) -> str:
    if project.done(item):
        return "done"
    if item.state in ("dropped", "draft", "open", "closed"):
        return item.state
    if item.type == "slice" and held(project, item):
        return "open"
    return "todo"


def serve_tree(project: Project, current: Item | None) -> str:
    import html
    chain = {current.id} | {a.id for a in current.ancestors()} if current else set()
    order = {"task": 1, "bug": 2, "slice": 3}

    def node(item: Item) -> str:
        here = ' aria-current="page"' if current is item else ""
        mark = serve_mark(project, item)
        struck = ' class="dropped"' if mark == "dropped" else ""
        row = (f'<a href="{serve_href(project, item.doc)}"{here}{struck} title="{html.escape(project.progress(item))}">'
               f'<i class="mark {mark}"></i><b>{html.escape(item.id)}</b> '
               f'<span>{html.escape(item.title)}</span><small>{html.escape(serve_short(project, item))}</small></a>')
        kids = sorted(item.children, key=lambda c: order.get(c.type, 0))
        if not kids:
            return f"<li>{row}</li>"
        open_ = " open" if item.id in chain or (not current and item in project.top) else ""
        return f"<li><details{open_}><summary>{row}</summary><ul>{''.join(map(node, kids))}</ul></details></li>"

    return f"<ul>{''.join(map(node, project.top))}</ul>" if project.top else "<p>No plan yet.</p>"


def serve_bar(project: Project, item: Item, caption: bool = False) -> str:
    """One bar for all the work under an item — done stories, tasks and bugs in their own colours,
    the rest empty — and a tick where the stories alone stand: one total, both figures (§13)."""
    import html
    if item.type in ("story", "task", "bug", "slice") or item.state == "dropped":
        return ""
    work = project.work(item)
    total = sum(t for _, t in work.values())
    if not total:
        return ""
    pct = lambda d, t: round(100 * d / t) if t else 0  # noqa: E731
    done = sum(d for d, _ in work.values())
    segs = "".join(f'<i class="{kind}" style="width:{100 * work[kind][0] / total:.2f}%"></i>'
                   for kind in ("story", "task", "bug") if work[kind][0])
    sd, st = work["story"]
    tick = f'<b style="left:{pct(sd, st)}%" title="stories {sd} of {st}"></b>' if st else ""
    parts = [f'<span class="{k}">{PLURAL[k]} {d} of {t}</span>' for k, (d, t) in work.items() if t]
    said = f"all work {done} of {total} ({pct(done, total)}%) · stories alone {sd} of {st} ({pct(sd, st)}%)"
    name = f'<figcaption><a href="{serve_href(project, item.doc)}">{html.escape(item.label)}</a></figcaption>' if caption else ""
    head = f"{item.label}: " if caption else ""
    return (f'<figure class="bar" aria-label="{html.escape(head + said)}">{name}'
            f'<div class="track">{segs}{tick}</div><p>{" · ".join(parts)} · <strong>all work {done} of {total} '
            f'({pct(done, total)}%)</strong>{f" · stories alone {pct(sd, st)}%" if st else ""}</p></figure>')


def serve_meta(project: Project, item: Item, repo: str | None) -> str:
    """Breadcrumbs and front-matter as badges; IDs link to their items."""
    import html

    def ref(ident: str) -> str:
        target = project.items.get(ident.split("/")[0])
        if not target:
            return html.escape(ident)
        return f'<a href="{serve_href(project, target.doc)}" title="{html.escape(target.title)}">{html.escape(ident)}</a>'

    crumbs = " › ".join(f'<a href="{serve_href(project, a.doc)}">{html.escape(a.label)}</a>'
                        for a in reversed(item.ancestors()))
    badges = [f'<span class="badge type">{html.escape(item.type)}</span>',
              f'<span class="badge {serve_mark(project, item)}">{html.escape(project.progress(item))}</span>']
    fm = item.fm
    for key in ("owner", "audience", "severity", "closed"):
        if fm.get(key):
            badges.append(f'<span class="badge">{key} {html.escape(str(fm[key]))}</span>')
    pr, issue, branch = fm.get("pr", ""), fm.get("issue", ""), fm.get("branch", "")
    for key, value, path in (("PR", pr, "pull"), ("issue", issue, "issues")):
        if isinstance(value, str) and value.isdigit():
            label = f"{key} #{value}"
            badges.append(f'<a class="badge" href="{repo}/{path}/{value}">{label}</a>' if repo
                          else f'<span class="badge">{label}</span>')
    for value in item_issues(item):
        label = f"issue #{value}"
        badges.append(f'<a class="badge" href="{repo}/issues/{value}">{label}</a>' if repo
                      else f'<span class="badge">{label}</span>')
    if branch:
        badges.append(f'<span class="badge"><code>{html.escape(branch)}</code></span>')
    rows = []
    task = project.absorber(item) if item.type in ("task", "bug") else None
    if task is not None:
        rows_first = [f"<dt>Absorbed by</dt><dd>{ref(task.id)}</dd>"]
    else:
        rows_first = []
    for key, label in (("covers", "Covers"), ("blocked_by", "Blocked by"), ("breaks", "Breaks"),
                       ("introduced_by", "Introduced by"), ("related", "Related"), ("absorbs", "Absorbs")):
        values = fm.get(key) or []
        values = [values] if isinstance(values, str) else values
        if isinstance(values, list) and values:
            if key == "covers" and item.parent:
                values = [f"{item.parent.id}/{v}" if "/" not in v else v for v in values]
            rows.append(f"<dt>{label}</dt><dd>{', '.join(ref(v) for v in values)}</dd>")
    order = str(fm.get("order") or "")
    if order.isdigit():
        rows_first.append(f"<dt>Order</dt><dd>{order}</dd>")
    rows = rows_first + rows
    links = f"<dl>{''.join(rows)}</dl>" if rows else ""
    return ((f'<nav class="crumbs">{crumbs}</nav>' if crumbs else "") + f'<div class="badges">{"".join(badges)}</div>'
            + serve_bar(project, item) + links)


# The tree's show/hide boxes: done shown, dropped hidden, until changed; kept per browser. The path
# to the page open is never hidden, and a done item with unfinished work under it (a bug) stays.
SERVE_TREE_SHOW = ('<p class="show">Show <label><input type="checkbox" id="show-done" checked> done</label> '
                   '<label><input type="checkbox" id="show-dropped"> dropped</label></p>')
SERVE_TREE_JS = ("for(const b of document.querySelectorAll('aside .show input')){const k='spry-'+b.id,"
                 "v=localStorage.getItem(k);if(v!==null)b.checked=v==='1';"
                 "b.onchange=()=>localStorage.setItem(k,b.checked?'1':'0')}")

SERVE_CSS = """
:root{--bg:#fff;--soft:#f7f8f5;--muted:#eef1ea;--code:#f4f6f1;--text:#171a16;--dim:#5c6458;--line:#e2e6dd;
--accent:#2f7d32;--accent-soft:#e9f4e6;--warn:#9a5b00;--warn-soft:#fdf3e2;--note:#2563a8;--note-soft:#eaf2fb;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#0e110e;--soft:#141814;--muted:#1b201b;--code:#161b16;--text:#e6ebe3;
--dim:#9aa496;--line:#252b24;--accent:#7cd67f;--accent-soft:rgb(124 214 127/10%);--warn:#f0b962;
--warn-soft:rgb(240 185 98/10%);--note:#7db3f0;--note-soft:rgb(125 179 240/10%);color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.6 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}header{position:sticky;top:0;z-index:2;display:flex;gap:16px;align-items:center;
padding:10px 20px;background:var(--bg);border-bottom:1px solid var(--line);flex-wrap:wrap}
header .brand{font-weight:700;color:var(--text);text-decoration:none}header nav{display:flex;gap:14px;flex-wrap:wrap}
header nav a{color:var(--dim);text-decoration:none}header nav a:hover{color:var(--accent)}
header form{margin-left:auto}header input{font:inherit;padding:5px 10px;border:1px solid var(--line);
border-radius:8px;background:var(--soft);color:var(--text);width:220px}
.wrap{display:grid;grid-template-columns:320px minmax(0,1fr)}
aside{position:sticky;top:53px;height:calc(100vh - 53px);overflow:auto;padding:12px 8px 40px;
border-right:1px solid var(--line);background:var(--soft);font-size:13.5px}
aside ul{list-style:none;margin:0;padding-left:12px}aside>ul{padding-left:0}
aside a{display:flex;gap:6px;align-items:baseline;padding:2px 6px;border-radius:6px;color:var(--text);text-decoration:none}
aside a:hover{background:var(--muted)}aside a[aria-current]{background:var(--accent-soft);color:var(--accent)}
aside a span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
aside small{color:var(--dim);font-family:var(--mono);font-size:11px}aside summary{list-style:none;cursor:pointer}
aside summary::-webkit-details-marker{display:none}aside summary>a::before{content:"▸";color:var(--dim);width:8px}
aside details[open]>summary>a::before{content:"▾"}aside li>a{padding-left:20px}
.mark{flex:none;width:8px;height:8px;border-radius:50%;border:1.5px solid var(--dim);align-self:center}
.mark.done{background:var(--accent);border-color:var(--accent)}.mark.open,.mark.closed{background:var(--warn);border-color:var(--warn)}
.mark.draft{border-style:dashed}.mark.dropped{background:var(--accent);border-color:var(--accent)}
aside a.dropped b,aside a.dropped span,.badge.dropped{text-decoration:line-through}
aside .show{margin:0 6px 8px;font-size:12px;color:var(--dim)}aside .show label{margin-left:8px}
aside:has(#show-dropped:not(:checked)) li:is(:has(>a.dropped),:has(>details>summary>a.dropped)):not(:has([aria-current])),
aside:has(#show-done:not(:checked)) li:is(:has(>a>.mark.done),:has(>details>summary>a>.mark.done)):not(:has([aria-current])):not(:has(.mark:not(.done):not(.dropped))){display:none}
.upkeep{font-size:13px;margin:8px 0 4px;padding:6px 12px;border-left:3px solid var(--line);color:var(--dim)}
.pick,.pick span{display:flex;gap:6px 14px;flex-wrap:wrap;align-items:center}.pick{font-size:13px;margin:8px 0 4px;padding:8px 12px;
border:1px solid var(--line);border-radius:8px;background:var(--soft)}.pick b{font-weight:600}
.pick select{max-width:100%}.pick button,.pick select{font:inherit;padding:2px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--text)}.badge.dropped{background:var(--accent-soft);color:var(--accent)}
main details{margin:8px 0}main summary{cursor:pointer}main summary small{color:var(--dim);margin-left:6px}
main{padding:24px 40px 80px;max-width:1200px}.path{font-family:var(--mono);font-size:12px;color:var(--dim)}
.crumbs{font-size:13px;color:var(--dim)}.crumbs a{color:var(--dim)}.badges{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
.badge{font-size:12px;padding:2px 8px;border-radius:999px;background:var(--muted);color:var(--text);text-decoration:none}
.badge.type{text-transform:uppercase;letter-spacing:.04em;font-weight:600}.badge.done{background:var(--accent-soft);color:var(--accent)}
.badge.open,.badge.closed{background:var(--warn-soft);color:var(--warn)}dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;font-size:13px;margin:6px 0}
dt{color:var(--dim)}dd{margin:0}h1,h2,h3{line-height:1.25}h1{font-size:28px;margin:12px 0 8px}h2{margin-top:32px;
padding-bottom:4px;border-bottom:1px solid var(--line)}code{font-family:var(--mono);font-size:.9em;background:var(--code);
padding:1px 4px;border-radius:4px}pre{background:var(--code);padding:12px 14px;border-radius:8px;overflow:auto}
pre code{padding:0;background:none}.dadd{color:var(--accent)}.ddel{color:var(--warn)}.dhunk{color:var(--note)}
.dhead{color:var(--dim)}p.warn{background:var(--warn-soft);color:var(--warn);padding:8px 12px;border-radius:8px}.gk{color:var(--accent);font-weight:600}.gs{color:var(--note)}.gc{color:var(--dim)}.gp{color:var(--dim)}.table{overflow:auto;margin:12px 0}table{border-collapse:collapse;width:100%}
th,td{border:1px solid var(--line);padding:5px 10px;text-align:left;vertical-align:top}th{background:var(--soft)}td:first-child{white-space:nowrap}
blockquote{margin:12px 0;padding:4px 14px;border-left:3px solid var(--note);background:var(--note-soft)}
li.task{list-style:none}li.task input{margin-left:-20px}mark{background:var(--warn-soft);color:inherit}
.hits li{margin:10px 0}.hits small{display:block;color:var(--dim)}
.bar{margin:10px 0 14px;max-width:640px}.bar figcaption{font-size:13px;font-weight:600}
.bar .track{position:relative;display:flex;height:10px;border-radius:999px;background:var(--muted);overflow:visible}
.bar .track i:first-child{border-radius:999px 0 0 999px}.bar .track i{height:100%}
.bar .track b{position:absolute;top:-4px;bottom:-4px;width:2px;margin-left:-1px;background:var(--text)}
.bar p{margin:4px 0 0;font-size:12px;color:var(--dim)}.bar p span{padding-left:12px;position:relative}
.bar p span::before{content:"";position:absolute;left:0;top:.35em;width:8px;height:8px;border-radius:2px}
.bar .track .story,.bar p .story::before{background:var(--accent)}.bar .track .task,.bar p .task::before{background:var(--note)}
.bar .track .bug,.bar p .bug::before{background:var(--warn)}
@media (max-width:800px){.wrap{display:block}aside{position:static;height:auto;max-height:40vh;border-right:0;
border-bottom:1px solid var(--line)}main{padding:16px}header input{width:100%}header form{margin-left:0;width:100%}}
"""


def qa_built(project: Project, story: Item) -> dict:
    """{"AC-1": (closed date, slice)} — the last closed slice that built each criterion: a slice of
    the story covering it, or any slice of a bug that `breaks` it, so a fix asks for a new run."""
    out = {}

    def note(ac: str, s: Item):
        when = str(s.fm.get("closed") or "")
        if s.state == "closed" and when and (ac not in out or when > out[ac][0]):
            out[ac] = (when, s)

    for s in story.kids("slice"):
        for ac in s.fm.get("covers") or []:
            note(ac, s)
    for b in project.of_type("bug"):
        for ref in b.fm.get("breaks") or []:
            if isinstance(ref, str) and ref.startswith(story.id + "/") and not gone(b):
                for s in b.kids("slice"):
                    note(ref.split("/", 1)[1], s)
    return out


def qa_rows(project: Project) -> list:
    """One dict per live criterion of a ready story: what built it, what proves it, its scenarios,
    its runs, and the one list of the QA page it belongs on (`ready`, `failing`, `retest`, `needs`;
    `tested` when no scenario checks it but a test does), or `""` when nothing is due."""
    out = []
    stories = sorted((s for s in project.of_type("story") if s.state == "ready" and not gone(s)),
                     key=lambda s: natural_key(s.id))
    for story in stories:
        built, scenarios, runs = qa_built(project, story), project.scenarios.get(story.id, []), project.runs.get(story.id, [])
        for ac, v in story.acs.items():
            if v["dropped"]:
                continue
            mine = [sc for sc in scenarios if ac in sc["acs"]]
            row = {"story": story, "ac": ac, "built": built.get(ac), "tests": project.tests.get(f"{story.id}/{ac}", []),
                   "scenarios": mine, "runs": [r for r in runs if r["ac"] == ac],
                   "decided": project.manual.get(story.id, {}).get(ac), "list": ""}
            decided, when = row["decided"], row["built"][0] if row["built"] else ""
            if decided and decided[3] == "fail":
                row["list"] = "failing"
            elif decided and when > decided[0]:
                row["list"] = "retest"
            elif not mine:
                row["list"] = "tested" if row["tests"] else "needs"
            elif when and not decided and any(sc["ready"] for sc in mine):
                row["list"] = "ready"
            out.append(row)
    return out


def patches_html(project: Project) -> str:
    """The project's own patches to the tool: why each, whether it went upstream, what it changes and
    its diff — and what `check` says of the tool. Read-only: `spry kit patch` saves and applies them."""
    import html
    esc = html.escape
    patches, problem = read_patches(project), unsaved_edit(project)
    path = tool_path(project)
    version = tool_line(tool_text(path), "VERSION") if os.path.isfile(native(path)) else "?"
    out = ["<h1>Tool patches</h1>",
           f"<p>Tool: <strong>{esc(version_said(version, len(patches)))}</strong>. A patch is this project's own "
           "change to <code>spry/tool/spry.py</code>, kept across updates: <code>spry patch save</code> keeps one, "
           "and <code>/spry:update</code> merges each back onto the new release.</p>"]
    if problem:
        out.append(f'<p class="warn">spry/tool/spry.py: {esc(problem)}</p>')
    if not patches:
        out.append("<p>No local patches: the tool is as spry shipped it.</p>")
    for p in patches:
        flags = [f for f, on in (("changes a check", changes_a_check(p)), ("not contributed yet", upstream_open(p))) if on]
        lines = []
        for line in p.body:
            kind = ("dhead" if line.startswith(("--- ", "+++ ")) else "dhunk" if line.startswith("@@")
                    else "dadd" if line.startswith("+") else "ddel" if line.startswith("-") else "")
            lines.append(f'<span class="{kind}">{esc(line)}</span>' if kind else esc(line))
        changed = len(patch_changes(p.body))
        out.append(f'<h2 id="{esc(p.name)}">{p.number:02d} · {esc(p.name)}'
                   + "".join(f' <span class="badge open">{esc(f)}</span>' for f in flags) + "</h2>"
                   f"<dl><dt>Why</dt><dd>{esc(p.header.get('Why', 'no reason given'))}</dd>"
                   f"<dt>Upstream</dt><dd>{esc(p.header.get('Upstream', 'not yet'))}</dd>"
                   f"<dt>Changes</dt><dd>{esc(p.header.get('Modules', '?'))}</dd>"
                   f"<dt>File</dt><dd><code>{esc(project.rel(p.path))}</code></dd></dl>"
                   f"<details><summary>The diff<small>{changed} line{'s' if changed != 1 else ''} changed</small></summary>"
                   f'<pre><code>{chr(10).join(lines).rstrip()}</code></pre></details>')
    return "".join(out)


def qa_html(project: Project) -> str:
    """The QA page: what to test next, what failed, what to run again, what needs scenarios, what
    waits, then every ready story criterion by criterion — read from the stories, their slices and
    `checks.md`. Read-only: a run is logged in `checks.md` (`spry/process/testing.md` → *The check log*)."""
    import html
    esc = html.escape
    rows = qa_rows(project)
    href = lambda item: serve_href(project, item.doc)  # noqa: E731

    def checks(story: Item, text: str, anchor: str = "") -> str:
        path = os.path.join(story.folder, "checks.md")
        if not os.path.isfile(native(path)):
            return esc(text)
        return f'<a href="{serve_href(project, path)}{"#" + esc(anchor) if anchor else ""}">{esc(text)}</a>'

    def scenario(sc: dict, fallback: str = "", story: Item | None = None) -> str:
        """A scenario as a link into the checks.md that holds it — another story's, when it covers `story`'s."""
        label = " · ".join(x for x in (sc["id"], sc["name"]) if x) or fallback
        return checks(sc["home"], label, heading_slug(sc["title"])) + (
            f' <small>in {esc(sc["home"].id)}</small>' if story and sc["home"] is not story else "")

    def ids(text: str) -> str:
        """Plan IDs in a note as links — the bug a `fail` names."""
        parts = re.split(r"\b([A-Z]+-\d+)\b", text)
        return "".join(f'<a href="{href(project.items[p])}" title="{esc(project.items[p].title)}">{esc(p)}</a>'
                       if n % 2 and p in project.items else esc(p) for n, p in enumerate(parts))

    def ref(r: dict) -> str:
        story = r["story"]
        return f'<a href="{href(story)}" title="{esc(story.title)}">{esc(story.id)}</a>/{esc(r["ac"])}'

    def built(r: dict) -> str:
        if not r["built"]:
            return "not yet"
        when, s = r["built"]
        return f'<a href="{href(s)}" title="{esc(s.title)}">{esc(s.id)}</a> {esc(when)}'

    def run(d) -> str:
        return f"{esc(d[0])} · <code>{esc(d[1].strip('`'))}</code> · {esc(d[2])}" if d else "—"

    def table(head: list, body: list) -> str:
        if not body:
            return "<p>Nothing.</p>"
        th = "".join(f"<th>{h}</th>" for h in head)
        return (f'<div class="table"><table><thead><tr>{th}</tr></thead><tbody>'
                + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>" for cells in body)
                + "</tbody></table></div>")

    def of(name: str) -> list:
        return [r for r in rows if r["list"] == name]

    def names(r: dict, ready_only: bool = False) -> str:
        return "<br>".join(scenario(sc, r["ac"], r["story"]) for sc in r["scenarios"]
                           if sc["ready"] or not ready_only) or "—"

    ready = sorted(of("ready"), key=lambda r: r["built"][0], reverse=True)
    failing, retest, needs, tested = of("failing"), of("retest"), of("needs"), of("tested")
    waiting = [(story, sc) for story in dict.fromkeys(r["story"] for r in rows)
               for sc in project.scenarios.get(story.id, []) if not sc["ready"] and sc["home"] is story]
    out = ["<h1>QA</h1>",
           "<p>Manual testing, from each ready story's <code>checks.md</code>, its slices and the tests that cite "
           "its criteria. Log a run in the story's <code>checks.md</code>; this page reads it. "
           f"<strong>{len(ready)}</strong> to test · <strong>{len(failing)}</strong> failing · "
           f"<strong>{len(retest)}</strong> to run again · <strong>{len(needs)}</strong> need scenarios, "
           f"<strong>{len(tested)}</strong> more a test proves · "
           f"<strong>{len(waiting)}</strong> waiting.</p>"]
    out += ["<h2>Ready to test</h2><p>Built, with a scenario that is ready, and never checked by hand. Newest first.</p>",
            table(["Criterion", "Story", "Built", "Scenarios", "Test"],
                  [[ref(r), esc(r["story"].title), built(r), names(r, True), "yes" if r["tests"] else "—"] for r in ready])]
    out += ["<h2>Failing</h2><p>The latest run of one of its scenarios failed. The criterion is not proven until it passes.</p>",
            table(["Criterion", "Story", "Failed", "Notes", "Built since"],
                  [[ref(r), esc(r["story"].title), run(r["decided"]),
                    ids(next((x["notes"] for x in r["runs"] if (x["line"], x["path"]) == r["decided"][4:6]), "")),
                    built(r) + " — run it again" if r["built"] and r["built"][0] > r["decided"][0] else "—"]
                   for r in failing])]
    out += ["<h2>Run again</h2><p>Passed by hand, then built again: a slice covering it, or a fix for a bug that "
            "breaks it, closed after the last run.</p>",
            table(["Criterion", "Story", "Last pass", "Built since"],
                  [[ref(r), esc(r["story"].title), run(r["decided"]), built(r)] for r in retest])]
    out += ["<h2>Needs scenarios</h2><p>No scenario in <code>checks.md</code> and no test cites it: nothing checks it. "
            "<code>/spry-qa:test-scenarios</code>, the QA add-on's, writes them.</p>",
            table(["Criterion", "Story", "Built"], [[ref(r), esc(r["story"].title), built(r)] for r in needs])]
    tests = lambda r: "<br>".join(f'<code>{esc(path)}</code>' for path in dict.fromkeys(t[0] for t in r["tests"]))  # noqa: E731
    out += ["<h2>No scenario, a test proves it</h2><p>A test cites it, and no scenario checks it by hand. Write one "
            "when a person should see it work too.</p>",
            f"<details><summary>{len(tested)} criteri{'on' if len(tested) == 1 else 'a'}</summary>"
            + table(["Criterion", "Story", "Built", "Tests"], [[ref(r), esc(r["story"].title), built(r), tests(r)] for r in tested])
            + "</details>" if tested else "<p>Nothing.</p>"]
    out += ["<h2>Waiting</h2><p>Scenarios written but not ready to run, and what each waits for.</p>",
            table(["Story", "Scenario", "Criteria", "Waits for"],
                  [[f'<a href="{href(story)}">{esc(story.label)}</a>', scenario(sc),
                    esc(", ".join(f"{o}/{a}" if o else a for o, a in sc["covers"])), ids(sc["waits"]) or "—"]
                   for story, sc in waiting])]
    out.append("<h2>By story</h2>")
    words = {"ready": "to test", "failing": "failing", "retest": "run again", "needs": "needs scenarios",
             "tested": "no scenario · a test proves it"}
    for story in dict.fromkeys(r["story"] for r in rows):
        mine = [r for r in rows if r["story"] is story]
        due = sum(1 for r in mine if r["list"] not in ("", "tested"))
        body = []
        for r in mine:
            d = r["decided"]
            result = "—" if not d else (f'<span class="badge {"done" if d[3] == "pass" else "open"}">{esc(d[3])}</span>')
            body.append([esc(r["ac"]), built(r), "yes" if r["tests"] else "—", names(r),
                         run(d) + (f" · {len(r['runs'])} run{'s' if len(r['runs']) != 1 else ''}" if r["runs"] else ""),
                         result, esc(words.get(r["list"], ""))])
        open_ = " open" if due else ""
        out.append(f"<details{open_}><summary><b>{esc(story.id)}</b> {esc(story.title)} "
                   f"<small>{due} due · {checks(story, 'checks.md') if os.path.isfile(native(os.path.join(story.folder, 'checks.md'))) else 'no checks.md'}"
                   f"</small></summary>"
                   + table(["AC", "Built", "Test", "Scenarios", "Last run", "Result", "Due"], body) + "</details>")
    if not rows:
        out.append("<p>No ready stories yet.</p>")
    return "".join(out)


def pick_types(project: Project, items: dict) -> list:
    """The kinds of work the backlog's picker offers: story, task and bug, then any other a row has, by level."""
    known = ["story", "task", "bug"]
    found = {work_type(row[0]) for rows in items.values() for row in rows}
    return known + [level for level in project.levels if level in found and level not in known]


def pick_owners(project: Project, items: dict) -> list:
    """Everyone a backlog row counts under, once whatever the capitals, by name; `"—"` last, when a row has nobody."""
    found = {}
    for key, rows in items.items():
        for row in rows:
            who = backlog_who(project, row[0], row[3] if key == "progress" else None)
            found.setdefault(who.lower(), who)
    nobody = found.pop("—", None)
    return [found[k] for k in sorted(found)] + ([nobody] if nobody else [])


def pick_read(project: Project, items: dict, query: dict) -> tuple:
    """(hidden milestones, hidden types, owner) as the backlog's link says. A group counts only when the
    form sent it (`pick`, `types`), so a link from before a group existed still shows all of it."""
    hide = {m.id for m in project.top} - set(query.get("show", [])) if "pick" in query and len(project.top) > 1 else set()
    hide_types = set(pick_types(project, items)) - set(query.get("type", [])) if "types" in query else set()
    owner = query.get("owner", [""])[0].strip()
    member = member_named(project, owner) if owner else None
    owner = member["name"] if member else owner
    return hide, hide_types, next((o for o in pick_owners(project, items) if o.lower() == owner.lower()), owner)


def serve_pick(project: Project, items: dict, hide: set, hide_types: set, owner: str) -> str:
    """The backlog's filters: a box per top-level item, when there are several, a box per type, and one
    owner. A plain GET form, so a view is a link to keep; nothing is written, and `spry plan backlog` is
    unchanged. An owner the link names and no row has is offered too, so an empty page says why."""
    import html

    def box(name, value, label, off):
        return (f'<label><input type="checkbox" name="{name}" value="{html.escape(value)}"'
                f'{"" if off else " checked"}> {html.escape(label)}</label>')

    names = pick_owners(project, items)
    if owner and owner not in names:
        names = sorted([n for n in names if n != "—"] + [owner], key=str.lower) + [n for n in names if n == "—"]
    options = "".join(f'<option value="{html.escape(value)}"{" selected" if value == owner else ""}>{html.escape(label)}</option>'
                      for value, label in [("", "Everyone")] + [(n, "No owner" if n == "—" else n) for n in names])
    tops = "".join(box("show", m.id, m.label, m.id in hide) for m in project.top) if len(project.top) > 1 else ""
    kinds = "".join(box("type", t, t, t in hide_types) for t in pick_types(project, items))
    return ('<form class="pick" method="get">'
            + (f'<span><b>Show</b><input type="hidden" name="pick" value="1">{tops}</span>' if tops else "")
            + f'<span><b>Type</b><input type="hidden" name="types" value="1">{kinds}</span>'
            f'<label><b>Owner</b> <select name="owner">{options}</select></label><button>Apply</button></form>')


def serve_page(project: Project, title: str, main: str, current: Item | None = None) -> bytes:
    import html
    s = project.spry
    nav = [("Home", os.path.join(s, "README.md")), ("Roadmap", os.path.join(project.plan_dir, "README.md")),
           ("Backlog", os.path.join(s, "BACKLOG.md")), ("Coverage", os.path.join(s, "COVERAGE.md")),
           ("Done", os.path.join(s, "DONE.md")), ("Knowledge", os.path.join(s, "knowledge")),
           ("Glossary", os.path.join(project.root, project.config.get("glossary", default("glossary")))),
           ("AGENTS.md", os.path.join(project.root, "AGENTS.md"))]
    links = "".join(f'<a href="{serve_href(project, p)}{"/" if os.path.isdir(native(p)) else ""}">{label}</a>'
                    for label, p in nav if os.path.exists(native(p)))
    if project.of_type("story"):
        links += '<a href="/-/qa">QA</a>'
    if os.path.isfile(native(os.path.join(project.root, ".spry", "view", "pace.md"))):
        links += '<a href="/-/pace">Pace</a>'
    if read_patches(project) or unsaved_edit(project):
        links += '<a href="/-/patches">Patches</a>'
    product = html.escape(project.config.get("product") or "spry")
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(title)} · {product}</title><style>{SERVE_CSS}</style></head><body>"
            f'<header><a class="brand" href="/">{product}</a><nav>{links}</nav>'
            f'<form action="/-/search"><input name="q" type="search" placeholder="Search the plan and knowledge"></form></header>'
            f'<div class="wrap"><aside>{SERVE_TREE_SHOW}{serve_tree(project, current)}</aside><main>{main}</main></div>'
            f'<script>{SERVE_TREE_JS}</script></body></html>')
    return page.encode("utf-8")


# ---------------------------------------------------------------- when a row was added, and since when at its stage
# Read from this clone's git history, so shown in `serve` alone: CI's shallow checkout has no history,
# and `backlog` and `view` stay as they are (a git walk on every checkout hook would slow them).

ADDED_CACHE, SINCE_CACHE, ADDED_LOCK = {}, {}, threading.Lock()


def local_time(seconds: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(seconds))


def backlog_added(project: Project) -> dict:
    """{item ID: when its file was first committed} — from `git log` over the plan folder, the earliest
    add kept for each ID, so a renamed file or folder keeps its date. Kept in `.spry/view/added.json`
    with the commit it was read at; a later read walks only the commits that one lacks — after a rebase
    or a switch of branch too — and the whole history only when that commit is gone. None when the history
    cannot be read: no commit yet, a shallow clone, git failing."""
    with ADDED_LOCK:   # `serve` reads it ahead in the background (`Snapshot`); a page waits for that read
        return added_read(project)


def added_read(project: Project) -> dict | None:
    head = git(project.root, "rev-parse", "HEAD").stdout.strip()
    if not head or git(project.root, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        return None
    if (project.root, head) in ADDED_CACHE:
        return ADDED_CACHE[(project.root, head)]
    path = os.path.join(project.root, ".spry", "view", "added.json")
    try:
        kept = json.loads(read(path))
        found, since = {k: int(v) for k, v in kept["added"].items()}, str(kept["head"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        found, since = {}, ""
    if since != head:
        if not since or git(project.root, "cat-file", "-e", f"{since}^{{commit}}").returncode != 0:
            found, span = {}, [head]
        else:   # what that commit lacks; an ID it dated keeps the earliest date either way
            span = [f"{since}..{head}"]
        done = git(project.root, "-c", "log.showRoot=true", "log", "--diff-filter=A", "--no-renames", "--format=@%at",
                   "--name-only", *span, "--", project.rel(project.plan_dir) or ".")
        if done.returncode != 0:
            return None
        prefixes = "|".join(sorted((re.escape(p) for p in project.type_of_prefix), key=len, reverse=True))
        named = re.compile(rf"^({prefixes})-(\d+)(?:-|\.md$|$)")
        at = 0
        for line in done.stdout.split("\n"):
            if line.startswith("@"):
                at = int(line[1:] or 0)
                continue
            ids = [m.group(1) + "-" + m.group(2) for part in line.split("/") for m in [named.match(part)] if m]
            if ids and at:
                found[ids[-1]] = min(at, found.get(ids[-1], at))
        try:
            os.makedirs(native(os.path.dirname(path)), exist_ok=True)
            write(path, json.dumps({"head": head, "added": found}, sort_keys=True) + "\n")
        except OSError:
            pass
    ADDED_CACHE.clear()
    ADDED_CACHE[(project.root, head)] = found
    return found


def stage_since(project: Project, item: Item, ref: str, stage: str) -> str:
    """When a slice being worked on reached the stage the backlog shows: the first commit of the run of
    revisions on its branch that give that stage — the fork's time when the stage began at or before it.
    "not committed" when this tree is on the branch and its own text gives another stage than its last
    commit. "" when the branch cannot be read."""
    name = ref.split("/", 1)[1] if ref.startswith(REMOTE + "/") else ref
    if not name:
        return ""
    path = "./" + project.rel(item.doc)

    def stage_at(rev):
        done = git(project.root, "show", f"{rev}:{path}")
        if done.returncode != 0:
            return None
        fm, _, _ = parse_front_matter(done.stdout)
        return slice_stage(fm or {}, done.stdout)[0]

    if current_branch(project) == name:
        tip = "HEAD"
        if stage_at(tip) != stage:
            return "not committed"
    else:
        tip = next((c for c in (f"{REMOTE}/{name}", name)
                    if git(project.root, "rev-parse", "-q", "--verify", f"{c}^{{commit}}").returncode == 0), None)
        if tip is None:
            return ""
    sha = git(project.root, "rev-parse", tip).stdout.strip()
    key = (project.root, item.id, sha, stage)
    if key in SINCE_CACHE:
        return SINCE_CACHE[key]
    main = main_branch(project)
    fork = next((f for f in (git(project.root, "merge-base", base, tip).stdout.strip() for base in (f"{REMOTE}/{main}", main)) if f), "")
    span = f"{fork}..{tip}" if fork else tip
    revs = [line.split() for line in git(project.root, "log", "--format=%H %at", span, "--", path).stdout.split("\n") if line.strip()]
    at = None
    for rev, when in revs:   # newest first, back to the first of the run at this stage
        if stage_at(rev) != stage:
            break
        at = int(when)
    else:
        if fork and (not revs or stage_at(fork) == stage):   # it began at or before the fork: the earlier time
            forked = int(git(project.root, "log", "-1", "--format=%at", fork).stdout.strip() or 0)
            at = min(forked, at) if at and forked else at or forked or None
    said = local_time(at) if at else ""
    SINCE_CACHE[key] = said
    return said


def backlog_local(project: Project) -> dict:
    """What `backlog_block` adds in `serve`: each row's *Added*, and *since* on a slice's stage."""
    added = backlog_added(project)
    branches = slice_branches(project)
    return {"added": lambda item: "—" if added is None else local_time(added[item.id]) if item.id in added else "not committed",
            "since": lambda item, stage: stage_since(project, item, branches.get(item.id) or branch_of(item), stage)}


class Snapshot:
    """The plan as last read, for `serve`. A page asked for more than SERVE_STALE seconds after the
    last read is answered from it while a fresh read runs in the background, so pages come at once
    even where reading the plan takes seconds, and a change shows by the next click. The page's own
    document is always read fresh."""

    def __init__(self, root: str):
        self.root, self.lock, self.busy = root, threading.Lock(), False
        self.project = Project(root)
        self.makers, self.at = block_makers(self.project), time.time()
        threading.Thread(target=self.ahead, args=(self.project,), daemon=True).start()

    @staticmethod
    def ahead(project):
        """The backlog's *Added* dates, read before a page asks: the first walk of a long history takes seconds."""
        try:
            backlog_added(project)
        except Exception:  # a page reads them again, and says what went wrong
            pass

    def get(self) -> tuple:
        with self.lock:
            if not self.busy and time.time() - self.at > SERVE_STALE:
                self.busy = True
                threading.Thread(target=self._read, daemon=True).start()
            return self.project, self.makers

    def _read(self):
        try:
            project = Project(self.root)
            makers = block_makers(project)
            with self.lock:
                self.project, self.makers = project, makers
            self.ahead(project)
        except BaseException:  # a config broken mid-edit: keep showing the last good read
            pass
        finally:
            with self.lock:
                self.at, self.busy = time.time(), False


def serve_response(project: Project, path: str, repo: str | None = None, makers: dict | None = None) -> tuple:
    """(status, content type, body, headers) for one GET. Read-only: nothing here writes a document."""
    import html
    import mimetypes
    from urllib.parse import parse_qs, quote, unquote, urlsplit
    url = urlsplit(path)
    redirect = lambda to: (302, "text/plain", b"", {"Location": quote(to)})  # noqa: E731
    if url.path == "/":
        home = os.path.join(project.spry, "README.md")
        return redirect("/" + project.rel(home if os.path.isfile(native(home)) else os.path.join(project.plan_dir, "README.md")))
    if url.path == "/-/search":
        query = (parse_qs(url.query).get("q") or [""])[0]
        hits = find(project, query, limit=30, marks=("\x01", "\x02")) if query.strip() else []
        rows = []
        for rel, _line, heading, snippet in hits:
            anchor = heading_slug(heading.split(" › ", 1)[1]) if " › " in heading else ""
            snippet = html.escape(snippet).replace("\x01", "<mark>").replace("\x02", "</mark>")
            rows.append(f'<li><a href="/{html.escape(quote(rel))}{"#" + html.escape(anchor) if anchor else ""}">{html.escape(heading)}</a>'
                        f'<small>{html.escape(rel)}</small>{snippet}</li>')
        found = f'<ol class="hits">{"".join(rows)}</ol>' if rows else ("<p>Nothing found.</p>" if query.strip() else "")
        return 200, "text/html; charset=utf-8", serve_page(project, f"Search {query}", f"<h1>Search: {html.escape(query)}</h1>{found}"), {}
    if url.path == "/-/pace":
        page = os.path.join(project.root, ".spry", "view", "pace.md")
        text = read(page) if os.path.isfile(native(page)) else "# Pace\n\nNo page yet: run `spry pace` to write it.\n"
        return 200, "text/html; charset=utf-8", serve_page(project, "Pace", md_html(text)), {}
    if url.path == "/-/qa":
        return 200, "text/html; charset=utf-8", serve_page(project, "QA", qa_html(project)), {}
    if url.path == "/-/patches":
        return 200, "text/html; charset=utf-8", serve_page(project, "Patches", patches_html(project)), {}
    if url.path.startswith("/-/item/"):
        ident = url.path[len("/-/item/"):]
        item, ts = project.items.get(ident), TS_ID.fullmatch(ident.upper())
        if item:
            return redirect("/" + project.rel(item.doc))
        story = project.items.get(f"{project.ids['story']}-{ts.group(1)}") if ts else None
        found = [sc for sc in project.scenarios.get(story.id, []) if sc["id"] == ts.group(0) and sc["home"] is story] if story else []
        if found:
            return 302, "text/plain", b"", {"Location": quote("/" + project.rel(os.path.join(story.folder, "checks.md")))
                                            + "#" + quote(heading_slug(found[0]["title"]))}
        return 404, "text/plain", b"no such item", {}
    rel = unquote(url.path).lstrip("/")
    parts = [p for p in rel.split("/") if p]
    doc = os.path.join(project.root, *parts)
    target = os.path.realpath(native(doc))
    real_root = os.path.realpath(native(project.root))
    inside = target == real_root or target.startswith(real_root + os.sep)
    real_parts = os.path.relpath(target, real_root).split(os.sep) if inside else []
    hidden = any(p.startswith(".") or p in SKIP_DIRS for p in parts + [p for p in real_parts if p != "."])
    if not inside or hidden or not os.path.exists(native(target)):  # a link to `.git` or `.env` is hidden too
        return 404, "text/html; charset=utf-8", serve_page(project, "Not found", f"<h1>Not found</h1><p><code>{html.escape(rel)}</code></p>"), {}
    if os.path.isdir(native(target)):
        for name in ("README.md", "INDEX.md"):
            if os.path.isfile(native(os.path.join(target, name))):
                return redirect("/" + "/".join(parts + [name]))
        if not url.path.endswith("/"):
            return redirect("/" + "/".join(parts) + "/")
        names = [n for n in sorted(os.listdir(native(target)), key=natural_key) if not n.startswith(".") and n not in SKIP_DIRS]
        items = "".join(f'<li><a href="./{html.escape(quote(n))}{"/" if os.path.isdir(native(os.path.join(target, n))) else ""}">'
                        f'{html.escape(n)}</a></li>' for n in names)
        return 200, "text/html; charset=utf-8", serve_page(project, rel or "/", f'<p class="path">{html.escape(rel)}</p><ul>{items}</ul>'), {}
    with open(native(target), "rb") as handle:
        data = handle.read()
    kind = mimetypes.guess_type(target)[0] or ""
    if kind in SERVE_RAW:  # an image a document shows; never a page that could run script
        return 200, kind, data, {"Content-Security-Policy": "sandbox; script-src 'none'"}
    try:
        text = data.decode("utf-8").replace("\r\n", "\n")  # a Windows checkout's CRLF, as `read` gives it
    except UnicodeDecodeError:
        return 200, "application/octet-stream", data, {"Content-Security-Policy": "sandbox; script-src 'none'"}
    head = f'<p class="path">{html.escape(project.rel(doc))}</p>'
    if not target.endswith(".md"):
        return 200, "text/html; charset=utf-8", serve_page(project, os.path.basename(target),
                                                           f"{head}<pre><code>{html.escape(text)}</code></pre>"), {}
    same = lambda p: os.path.normcase(os.path.normpath(p))  # noqa: E731 — Windows: `/` and `\` name one file
    makers = {same(k): v for k, v in (block_makers(project) if makers is None else makers).items()}
    picker = ""
    if same(doc) == same(os.path.join(project.spry, "BACKLOG.md")):
        items = backlog(project)
        hide, hide_types, owner = pick_read(project, items, parse_qs(url.query))
        picker = serve_pick(project, items, hide, hide_types, owner)
    for name, make, _required in makers.get(same(doc), []):
        page = name == "backlog" and bool(picker)
        if page:   # the backlog page: this clone's dates, and the link's choices, rendered only
            make = lambda: backlog_block(project, doc, hide=hide, local=backlog_local(project), items=items,
                                         stale=claim_staleness(project, fetch=False),
                                         hide_types=hide_types, for_owner=owner)  # noqa: E731
        made = make()
        if page:
            made = backlog_times(project, made)   # this clone's hint, rendered only: never in the file
        text = replace_block(text, name, made) or text
    item = next((i for i in project.items.values() if same(i.doc) == same(doc)), None)
    fm, start, _ = parse_front_matter(text)
    body = "\n".join(text.split("\n")[start:]) if fm is not None else text
    meta = serve_meta(project, item, repo) if item else ""
    if item is not None and item.type in ("slice", "story", "task", "bug") and not project.done(item) and not gone(item) \
            and pace_estimator(project)["fit"] is not None:
        got = pace_estimate(project, item)
        kind = (pace_estimator(project)["kinds"].get(item.type) if item.type != "slice" and got is None else None)
        said = estimate_text(got) if got else f"a {item.type} typically {rough_time(kind[0])}–{rough_time(kind[2])}" if kind else ""
        if said:
            meta += f'<p class="upkeep">Time: {html.escape(said)} — a hint from this clone\'s pace history, never a target</p>'
    if doc in (os.path.join(project.spry, "BACKLOG.md"), os.path.join(project.spry, "README.md")):
        meta += f'<p class="upkeep">{html.escape(upkeep_line(project))}</p>'  # this checkout's: never in the file
    meta += picker
    if doc == os.path.join(project.spry, "README.md"):  # the home page: a bar for each top-level item
        meta += "".join(serve_bar(project, m, True)
                        for m in project.top)
    title = item.label if item else (fm or {}).get("title") or os.path.basename(target)
    return 200, "text/html; charset=utf-8", serve_page(project, title, head + meta + md_html(body), item), {}


def serve(root: str, port: int | None = None, open_browser: bool = True, say=print) -> None:
    """Browse the plan and knowledge at http://127.0.0.1:<port>/ until Ctrl-C. Local only."""
    import http.server
    import webbrowser
    say("spry: reading the plan …")
    snapshot, repo = Snapshot(root), github_url(root)
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            if host not in ("127.0.0.1", "localhost"):
                self.send_error(403, "spry serve answers only on 127.0.0.1 and localhost")
                return
            try:
                with lock:  # one page at a time: `find` writes the search index
                    project, makers = snapshot.get()
                    code, ctype, body, headers = serve_response(project, self.path, repo, makers)
            except Exception as e:  # a broken document shows as an error page, not a dead server
                code, ctype, headers = 500, "text/plain; charset=utf-8", {}
                body = f"spry serve: {type(e).__name__}: {e}".encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = None
    for candidate in [port] if port else range(SERVE_PORT, SERVE_PORT + 10):
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            break
        except OSError as e:
            if port:
                raise SystemExit(f"cannot listen on port {candidate}: {e}")
    if server is None:
        raise SystemExit(f"ports {SERVE_PORT}–{SERVE_PORT + 9} are all taken — pass --port")
    server.daemon_threads = True

    def warm():
        with lock:
            find(snapshot.project, "spry")  # builds the search index once, so the first search is quick
    threading.Thread(target=warm, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_address[1]}/"
    say(f"spry: serving {address} — read-only, this machine only. Ctrl-C stops it.")
    sys.stdout.flush()
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# ---------------------------------------------------------------- commands

def args_view(p):
    p.add_argument("--since", help="only when the plan or a test changed since this commit (for git hooks)")


def cmd_view(project, args) -> int:
    written = view(project, args.since)
    if written:
        print(("spry: refreshed " if args.since else "wrote: ") + ", ".join(written))
    return 0


command("view", "write the backlog, coverage and done pages for this working tree to .spry/view/ (`backlog --write`)",
        args_view, cmd_view)


def args_serve(p):
    p.add_argument("--port", type=int, help=f"default: the first free one from {SERVE_PORT}")
    p.add_argument("--no-open", action="store_true", help="do not open a browser")


def cmd_serve(project, args) -> int:
    serve(project.root, args.port, not args.no_open)
    return 0


command("serve", "browse the plan and knowledge in a browser, read-only, on this machine", args_serve, cmd_serve)


def args_hooks(p):
    p.add_argument("--remove", action="store_true", help="remove the hooks spry wrote")


def cmd_hooks(project, args) -> int:
    print("\n".join(hooks(project, args.remove)) or "no spry hooks here")
    return 0


command("hooks", "git hooks that refresh .spry/view/ after a checkout or a pull", args_hooks, cmd_hooks)
