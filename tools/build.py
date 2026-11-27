#!/usr/bin/env python3
"""Build the homework artefacts from their sources. Standard library only.

    python3 tools/build.py

Writes:
  process-baseline/result.html     page template with Manrope embedded (the file participants download)
  process-baseline/example.html    the same page with baseline.example.json appended
  plugins/ai-native/skills/process-baseline/   Claude Code skill: SKILL.md from the README protocol + assets
  dist/process-baseline.zip        the skill folder as a zip for claude.ai upload (not committed)
"""
import base64, json, re, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HW = ROOT / 'process-baseline'
SKILL = ROOT / 'plugins' / 'ai-native' / 'skills' / 'process-baseline'
VERSION = json.loads((ROOT / 'plugins/ai-native/.claude-plugin/plugin.json').read_text())['version']


def data_block(obj):
    return '<script type="application/json" id="baseline">' + json.dumps(obj, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n'


def build_page():
    src = (HW / 'src' / 'result.src.html').read_text(encoding='utf-8')
    font = base64.b64encode((HW / 'src' / 'manrope-cyr.woff2').read_bytes()).decode()
    assert '__MANROPE__' in src
    page = src.replace('__MANROPE__', font)
    assert not re.search(r'(src|href)=["\']?https?:', page), 'external reference in template'
    (HW / 'result.html').write_text(page, encoding='utf-8')
    example = json.loads((HW / 'baseline.example.json').read_text(encoding='utf-8'))
    (HW / 'example.html').write_text(page + data_block(example), encoding='utf-8')
    return page


def build_skill(page):
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    start = readme.index('## Протокол для агента')
    end = readme.index('\n---\n', start)
    protocol = readme[start:end].strip()
    protocol = protocol.replace('## Протокол для агента', '# Один процесс: точка до', 1)
    protocol = protocol.replace('](process-baseline/baseline.example.json)', '](baseline.example.json)')
    head = f"""---
name: process-baseline
description: Домашнее задание к лекции 1 курса AI-native organizations. За 20-30 минут ставит компанию на один из пяти уровней AI-native, проводит короткое интервью об одном еженедельном процессе и записывает его цифры «до» с пометкой «измерено» или «оценка» и способом перемерить к Demo Day. Результат: страница index.html, process-card.md и baseline.json в ~/aim-process. Use when the user mentions «домашка лекции 1», «точка до», «process baseline», «один процесс», or the AI-native course homework.
license: MIT
metadata:
  version: {VERSION}
  author: Stepan Gershuni
---

Шаблон страницы лежит рядом с этим файлом: `result.html`. В пути А копируй его, а не скачивай.
Пример данных: `baseline.example.json`. Источник этого текста: README.md репозитория
https://github.com/Gerstep/ai-native-plugin.

"""
    if SKILL.exists():
        shutil.rmtree(SKILL)
    (SKILL / 'agents').mkdir(parents=True)
    (SKILL / 'SKILL.md').write_text(head + protocol + '\n', encoding='utf-8')
    (SKILL / 'result.html').write_text(page, encoding='utf-8')
    shutil.copy(HW / 'baseline.example.json', SKILL / 'baseline.example.json')
    (SKILL / 'agents' / 'openai.yaml').write_text(
        'interface:\n'
        '  display_name: "Один процесс: точка до"\n'
        '  short_description: "Домашка лекции 1: уровень компании, один процесс и его цифры до"\n'
        '  default_prompt: "Проведи меня по домашнему заданию к лекции 1."\n', encoding='utf-8')
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    zpath = dist / 'process-baseline.zip'
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SKILL.rglob('*')):
            if f.is_file():
                z.write(f, Path('process-baseline') / f.relative_to(SKILL))
    return zpath


if __name__ == '__main__':
    page = build_page()
    z = build_skill(page)
    print('result.html', len(page) // 1024, 'KB;', 'zip', z.stat().st_size // 1024, 'KB;', 'version', VERSION)
