#!/usr/bin/env python3
"""Харнесс навыка windows-shell-dsh (класс static, DSH-версия). Только stdlib.

Запуск из папки навыка:
    python scripts/harness.py            # exit 0 = все проверки прошли
    python scripts/harness.py --mutate   # exit 1 = мутация покраснила проверку

Что доказывает:
  * env_probe.py на временных фикстурах (shadow stdlib, чистый каталог, отсутствующая папка);
  * eol.py классифицирует CRLF / LF / MIXED по байтам;
  * classpath_jar.py собирает манифест Class-Path и отказывает на отсутствующем jar;
  * DSH-тело оболочки содержит ключевые факты (pwsh = PowerShell 5.1, Get-Content, BOM,
    cp1251, JAVA_HOME, &&, UTF-16, лимит командной строки) и секцию ## Harness.

--mutate: КОПИЯ SKILL.md портится (PowerShell 5.1 -> PowerShell 7) и обязана покраснить
проверку структуры. Файлы навыка не мутируются.
"""
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
MUTATE = "--mutate" in sys.argv
fails = []

FACTS = ["PowerShell 5.1", "pwsh", "Get-Content", "cp1251", "&&", "BOM", "JAVA_HOME", "UTF-16", "32 тыс"]
NEED = ["Доказывает:", "Запуск:", "Ожидание:", "Класс: static", "Мутация:", "Не покрывает:"]


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok or not detail else f"  [{detail}]"))
    if not ok:
        fails.append(name)


def run_py(script, *args, timeout=180):
    return subprocess.run([sys.executable, str(script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def text_problems(text):
    problems = []
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        problems.append("нет frontmatter")
    else:
        fm = m.group(1)
        if not re.search(r"^name:\s*windows-shell-dsh\s*$", fm, re.M):
            problems.append("name не windows-shell-dsh")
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
    return problems


def main():
    skill = HERE / "SKILL.md"
    text = skill.read_text(encoding="utf-8")
    problems = text_problems(text)
    if not (HERE / "CHANGELOG.md").is_file():
        problems.append("нет CHANGELOG.md")
    for name in ("env_probe.py", "eol.py", "classpath_jar.py"):
        if not (HERE / "scripts" / name).is_file():
            problems.append("нет scripts/" + name)
    check("skill-structure", not problems, "; ".join(problems)[:300])

    scripts = HERE / "scripts"
    with tempfile.TemporaryDirectory(prefix="wsdsh_harness_") as td:
        td = Path(td)
        # --- env_probe.py на фикстурах ---
        shadow = td / "shadow"
        shadow.mkdir()
        (shadow / "json.py").write_text("# stdlib shadow\n", encoding="ascii")
        (shadow / "struct.py").write_text("# stdlib shadow\n", encoding="ascii")
        r = run_py(scripts / "env_probe.py", shadow)
        check("env-probe-shadow", r.returncode == 0
              and "named like stdlib modules" in r.stdout and "json.py" in r.stdout,
              f"rc={r.returncode}")
        clean = td / "clean"
        clean.mkdir()
        r = run_py(scripts / "env_probe.py", clean)
        check("env-probe-clean", r.returncode == 0
              and "no stdlib-named .py files" in r.stdout, f"rc={r.returncode}")
        r = run_py(scripts / "env_probe.py", td / "no_such_dir")
        check("env-probe-missing-dir", r.returncode == 0
              and "does not exist" in r.stdout, f"rc={r.returncode}")

        # --- eol.py: классификация по байтам ---
        crlf_f, lf_f, mixed_f = td / "crlf.txt", td / "lf.txt", td / "mixed.txt"
        crlf_f.write_bytes(b"a\r\nb\r\n")
        lf_f.write_bytes(b"a\nb\n")
        mixed_f.write_bytes(b"a\r\nb\n")
        r1 = run_py(scripts / "eol.py", crlf_f)
        r2 = run_py(scripts / "eol.py", lf_f)
        r3 = run_py(scripts / "eol.py", mixed_f)
        check("eol-classify", r1.returncode == 0 and "-> CRLF" in r1.stdout
              and r2.returncode == 0 and "-> LF" in r2.stdout
              and r3.returncode == 1 and "MIXED" in r3.stdout,
              f"rc={r1.returncode}/{r2.returncode}/{r3.returncode}")

        # --- classpath_jar.py: манифест Class-Path и отказ на missing ---
        j1, j2 = td / "a.jar", td / "b.jar"
        for j in (j1, j2):
            with zipfile.ZipFile(j, "w") as z:
                z.writestr("dummy.txt", "x")
        lst = td / "jars.txt"
        lst.write_text(f"{j1}\n{j2}\n", encoding="ascii")
        out_jar = td / "cp.jar"
        r = run_py(scripts / "classpath_jar.py", out_jar, f"@{lst}")
        manifest = ""
        if out_jar.exists():
            with zipfile.ZipFile(out_jar) as z:
                manifest = z.read("META-INF/MANIFEST.MF").decode("ascii")
        check("classpath-jar-build", r.returncode == 0 and out_jar.exists()
              and "Class-Path:" in manifest
              and j1.resolve().as_uri() in manifest.replace("\r\n ", "")
              and j2.resolve().as_uri() in manifest.replace("\r\n ", ""),
              f"rc={r.returncode}")
        lst_bad = td / "jars_bad.txt"
        lst_bad.write_text(f"{j1}\n{td / 'gone.jar'}\n", encoding="ascii")
        out2 = td / "cp2.jar"
        r = run_py(scripts / "classpath_jar.py", out2, f"@{lst_bad}")
        check("classpath-jar-missing", r.returncode == 1 and not out2.exists(),
              f"rc={r.returncode}")

    if MUTATE:
        anchor = "Класс: static"
        if text.count(anchor) != 1:
            check("mutation-applied", False, "якорь не найден ровно один раз")
        else:
            mutated = text.replace(anchor, "Класс: other")
            mutated_problems = text_problems(mutated)
            if mutated_problems:
                check("skill-structure (mutated copy)", False,
                      "; ".join(mutated_problems)[:300])
                print("mutation red: проверка поймала испорченную копию SKILL.md")
            else:
                check("mutation-not-red", False, "мутация не покраснила проверку структуры")
    print(f"итог: {'ПРОВАЛ' if fails else 'ПРОВЕРЕНО'} ({len(fails)} FAIL)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
