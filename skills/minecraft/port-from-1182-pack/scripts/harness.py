#!/usr/bin/env python3
"""Харнесс навыка port-from-1182-pack (класс static, DSH-версия). Только stdlib.

Проверяет структуру DSH-версии справочника по переносу контента из 1.18.2 Forge:
фронтматтер, ключевые разделы и факты (onEvent, KubeJS, Lost Cities, Custom Portal API,
DeceasedCraft 5.5.5), ссылки на связанные навыки и секцию ## Harness.
--mutate портит КОПИЮ SKILL.md (убирает обязательный факт) и требует красной проверки.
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
    "1.18.2", "DeceasedCraft 5.5.5", "onEvent", "KubeJS", "Lost Cities",
    "Custom Portal API", "BOP", "modpack-port-neoforge", "kubejs-neoforge-2101",
    "## KubeJS 1802 -> 2101", "## Portals (Custom Portal API in 5.5.5)",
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
        if not re.search(r"^name:\s*port-from-1182-pack\s*$", fm, re.M):
            problems.append("name не port-from-1182-pack")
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
    return problems


def main():
    problems = body_problems(HERE)
    check("skill-structure", not problems, "; ".join(problems)[:300])
    if MUTATE:
        with tempfile.TemporaryDirectory(prefix="p1182_mut_") as td:
            dst = Path(td) / "port-from-1182-pack"
            shutil.copytree(HERE, dst)
            text = (dst / "SKILL.md").read_text(encoding="utf-8")
            anchor = "## KubeJS 1802 -> 2101"
            if text.count(anchor) != 1:
                check("mutation-applied", False, "якорь не найден ровно один раз")
            else:
                (dst / "SKILL.md").write_text(text.replace(anchor, "## KubeJS 1802 -> 2110"), encoding="utf-8")
                mutated = body_problems(dst)
                if mutated:
                    check("skill-structure (mutated copy)", False, "; ".join(mutated)[:300])
                    print("mutation red: проверка поймала испорченную копию SKILL.md")
                else:
                    check("mutation-not-red", False)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
