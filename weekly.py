"""Draft Behind the Code Weekly from LLVM tests. Python 3.11+, standard library only."""

import argparse
from datetime import date, datetime, time, timedelta, timezone
from itertools import zip_longest
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
UPSTREAM = 'https://github.com/llvm/llvm-project'
API = 'https://api.github.com/repos/llvm/llvm-project/commits'
TRACKS = {
    'cpp': (('clang/test/SemaTemplate', 'clang/test/SemaCXX', 'clang/test/CXX', 'libcxx/test/std'), ('.cpp', '.cppm'), 'C++'),
    'c': (('clang/test/Sema',), ('.c',), 'C'),
    'llvm': (('llvm/test/Transforms',), ('.ll',), 'LLVM IR'),
}
BEIJING = timezone(timedelta(hours=8))
WEEK = timedelta(days=7)
LIMIT = 5


def monday(week):
    today = datetime.now(BEIJING).date()
    current = today - timedelta(days=today.weekday())
    if not week:
        return current - WEEK
    if not re.fullmatch(r'\d{4}-W\d{2}', week):
        raise ValueError('请使用 ISO 周，例如 2026-W50')
    start = date.fromisoformat(week + '-1')
    if start >= current:
        raise ValueError('只发布已结束的周')
    return start


def timestamp(day):
    return datetime.combine(day, time.min, BEIJING).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def github(suffix):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'behind-the-code-weekly'}
    token = os.getenv('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urlopen(Request(API + suffix, headers=headers), timeout=45) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 403 and exc.headers.get('X-RateLimit-Remaining') == '0':
            raise SystemExit('GitHub API 额度已用完，请稍后重试或设置 GITHUB_TOKEN。') from exc
        raise


def candidates(start, paths=TRACKS['cpp'][0]):
    items = {}
    since, until = timestamp(start), timestamp(start + WEEK)
    for path in paths:
        page = 1
        while True:
            params = dict(sha='main', path=path, since=since, until=until, per_page=100, page=page)
            batch = github('?' + urlencode(params))
            for item in batch:
                metadata = item['commit']
                if not since <= metadata['committer']['date'] < until:
                    continue
                subject = metadata['message'].splitlines()[0]
                if re.search(r'\b(revert|reapply|formatting|NFC)\b', subject, re.I):
                    continue
                items[item['sha']] = subject
            if len(batch) < 100:
                break
            page += 1
    keywords = r'constexpr|consteval|template|deduc|lambda|concept|constraint|reflect|NTTP|C\+\+\d+|ranges'
    return sorted(items.items(), key=lambda row: not re.search(keywords, row[1], re.I))


def ir_input(lines):
    instructions = []
    for line in lines:
        text = line[1:].strip()
        if not text or text.startswith(';'):
            continue
        if text.startswith(('}', 'define ')):
            break
        instructions.append(text)
        if text.startswith('ret '):
            return '\n'.join(instructions)
    return None


def excerpt(patch, language='cpp'):
    """Keep a small window from one diff hunk, using new-file line numbers."""
    for hunk in re.split(r'^@@ -\d+(?:,\d+)? \+', patch, flags=re.M)[1:]:
        header, _, body = hunk.partition('\n')
        first = int(header.split(' ', 1)[0].split(',')[0])
        lines = [line for line in body.splitlines() if line.startswith((' ', '+'))]
        for index, line in enumerate(lines):
            if not line.startswith('+'):
                continue
            statement = line[1:].strip()
            source, _, comment = statement.partition('//')
            assertion = re.fullmatch(r'static_assert\s*\((.+)\);', source.strip())
            if language == 'llvm':
                if not re.fullmatch(r';\s*CHECK(?:-NEXT)?:\s*ret\s+.+', statement):
                    continue
                original = ir_input(lines[index + 1:index + 16])
                if not original:
                    continue
                kind, prompt = '优化', original
            elif source.strip() and 'expected-error' in comment:
                kind, prompt = '诊断', source.strip()
            elif language == 'cpp' and assertion and 'expected-' not in comment:
                kind = '断言'
                prompt = assertion[1].strip().removeprefix('!').strip()
            else:
                continue
            window = lines[max(0, index - 4):index + 6]
            if any(len(part) > 240 or '```' in part for part in window + prompt.splitlines()):
                continue
            return kind, first + index, prompt, '\n'.join(part[1:].rstrip() for part in window).strip()
    return None


def inline(text):
    return '`' + text.replace('`', "'").strip() + '`'


def ranked(start):
    queues = [candidates(start, paths) for paths, _, _ in TRACKS.values()]
    for row in zip_longest(*queues):
        for language, item in zip(TRACKS, row, strict=True):
            if item:
                yield language, *item


def select(start):
    cards = []
    used = set()
    details = {}
    for language, sha, subject in ranked(start):
        if sha in used:
            continue
        if sha not in details:
            if len(details) >= 25:
                break
            details[sha] = github('/' + sha)['files']
        paths, extensions, track = TRACKS[language]
        for file in details[sha]:
            path = file['filename']
            if not path.startswith(tuple(p + '/' for p in paths)) or not path.endswith(extensions):
                continue
            sample = excerpt(file.get('patch', ''), language)
            if not sample:
                continue
            kind, line, prompt, code = sample
            url = f'{UPSTREAM}/blob/{sha}/{quote(path)}#L{line}'
            question = {
                '诊断': '哪条规则让这行代码不合法？再找找附近的 `expected-note`。',
                '断言': '上游断言检查的是这个条件，还是它的否定？为什么？',
                '优化': '运行原文件 `RUN:` 指定的优化后，`ret` 会返回什么？对照 `CHECK` 里的预期。',
            }[kind]
            used.add(sha)
            cards.append(f'''## {len(cards) + 1}. {track} · {kind}题 · {inline(Path(path).name)}

[{inline(subject)}]({UPSTREAM}/commit/{sha})

{question}

```{language}
{prompt}
```

<details>
<summary>展开上游测试片段</summary>

```{language}
{code}
```

[阅读完整测试 · 第 {line} 行]({url})

</details>''')
            break
        if len(cards) == LIMIT:
            break
    return cards


def publish(start, root=ROOT):
    key = start.strftime('%G-W%V')
    target = root / 'weekly' / (key + '.md')
    if target.exists():
        print(f'{key} 已存在，保留原稿。')
        return
    cards = select(start)
    if not cards:
        print(f'{key} 没有符合条件的片段，跳过。')
        return
    title = f'{key} · {len(cards)} 道编译器测试阅读题'
    body = f'''# {title}

[代码背后 · Behind the Code Weekly](../README.md) · {start} — {start + timedelta(days=6)} · 北京时间

本期自动选自 [LLVM 项目](https://github.com/llvm/llvm-project)（[Apache-2.0 with LLVM Exceptions]({UPSTREAM}/blob/main/LICENSE.TXT)）。片段只展示改动附近的代码，不保证完整或能单独编译。请结合原文件的 `RUN:`、语言版本和预期诊断阅读。

'''
    readme = root / 'README.md'
    before, _, rest = readme.read_text(encoding='utf-8').partition('<!-- archive:start -->\n')
    archive, end, after = rest.partition('<!-- archive:end -->')
    if not end:
        raise ValueError('README 缺少归档标记')
    rows = archive.strip().splitlines() + [f'- [{title}](weekly/{key}.md)']
    index = '\n'.join(sorted(rows, reverse=True)) + '\n'
    target.parent.mkdir(exist_ok=True)
    target.write_text(body + '\n\n'.join(cards) + '\n', encoding='utf-8')
    readme.write_text(before + '<!-- archive:start -->\n' + index + end + after, encoding='utf-8')
    print(f'生成 {target}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--week', help='ISO 周，默认上一个完整的北京时间自然周')
    publish(monday(parser.parse_args().week))
