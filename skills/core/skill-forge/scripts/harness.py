#!/usr/bin/env python3
"""Харнесс skill-forge для DSH-версии (класс static). Только stdlib.

Проверяет структуру DSH-версии навыка: фронтматтер, обязательные шаги 1-7,
правила проверки (чистый контекст, две-три новые задачи, правило нового довода),
секцию ## Harness и наличие references/tool-call.md. --mutate портит КОПИЮ SKILL.md
(убирает обязательный факт) и требует, чтобы проверка покраснела.
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
MUTATE = "--mutate" in sys.argv
fails = []

FACTS = [
    "## Шаг 1. Поищи готовое",
    "## Шаг 5. Проверь навык",
    "## Шаг 7. Сопровождай",
    "чистым контекстом",
    "две-три новые задачи",
    "без нового довода",
    "не прошедший проверку, не сохраняется",
    "references/tool-call.md",
]
NEED = ["Доказывает:", "Запуск:", "Ожидание:", "Класс: static", "Мутация:", "Не покрывает:"]


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok or not detail else f"  [{detail}]"))
    if not ok:
        fails.append(name)


def body_problems(root):
    path = root / "SKILL.md"
    if not path.is_file():
        return ["нет SKILL.md"]
    text = path.read_text(encoding="utf-8")
    problems = []
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        problems.append("нет frontmatter")
    else:
        fm = m.group(1)
        if not re.search(r"^name:\s*skill-forge\s*$", fm, re.M):
            problems.append("name не skill-forge")
        dm = re.search(r'^description:\s*"(.*)"\s*$', fm, re.M)
        if not dm:
            problems.append("нет description в кавычках")
        elif not (0 < len(dm.group(1)) <= 500):
            problems.append("description длиннее 500 или пуст")
    for fact in FACTS:
        if fact not in text:
            problems.append("нет факта: " + fact)
    hm = re.search(r"^## Harness\n(.*?)\Z", text, re.M | re.S)
    if not hm:
        problems.append("нет секции ## Harness")
    elif not all(s in hm.group(1) for s in NEED):
        problems.append("секция Harness не в формате контракта")
    if "TODO" in text:
        problems.append("остался TODO")
    if not (root / "CHANGELOG.md").is_file():
        problems.append("нет CHANGELOG.md")
    if not (root / "references" / "tool-call.md").is_file():
        problems.append("нет references/tool-call.md")
    return problems


def main():
    problems = body_problems(HERE)
    check("skill-structure", not problems, "; ".join(problems)[:300])
    if MUTATE:
        with tempfile.TemporaryDirectory(prefix="sf_mut_") as td:
            dst = Path(td) / "skill-forge"
            shutil.copytree(HERE, dst)
            text = (dst / "SKILL.md").read_text(encoding="utf-8")
            anchor = "без нового довода"
            if text.count(anchor) != 1:
                check("mutation-applied", False, "якорь не найден ровно один раз")
            else:
                (dst / "SKILL.md").write_text(text.replace(anchor, "без довода"), encoding="utf-8")
                mutated = body_problems(dst)
                if mutated:
                    check("skill-structure (mutated copy)", False, "; ".join(mutated)[:300])
                    print("mutation red: проверка поймала испорченную копию SKILL.md")
                else:
                    check("mutation-not-red", False)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
