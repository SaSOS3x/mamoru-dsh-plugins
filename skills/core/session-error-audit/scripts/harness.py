#!/usr/bin/env python3
"""Харнесс навыка session-error-audit (класс static, DSH-версия). Только stdlib.

На синтетическом экспорте журнала DSH запускает scripts/scan_fail.py и scripts/classify.py:
жёсткий сбой (isError / exit code), мягкий сбой (Traceback) и успешный вызов.
--mutate заменяет в КОПИИ экспорта ошибочный результат на успешный и требует, чтобы
проверка это заметила.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
MUTATE = "--mutate" in sys.argv
fails = []


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok or not detail else f"  [{detail}]"))
    if not ok:
        fails.append(name)


def event(seq, etype, data=None, **extra):
    rec = {"seq": seq, "type": etype, "time": 1700000000000 + seq * 1000}
    if data is not None:
        rec["data"] = data
    rec.update(extra)
    return json.dumps(rec, ensure_ascii=False)


def write_export(export_dir, mutated=False):
    """Один успешный вызов, один жёсткий isError, один мягкий Traceback, один exit code 2."""
    export_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps({"type": "session", "id": "session-test", "cwd": "C:/work/demo",
                    "delegationDepth": 0, "agentPreset": "standard"}, ensure_ascii=False),
        event(1, "tool/call", {"callId": "c1", "name": "pwsh", "arguments": '{"command":"bad"}',
                                "turn": 1, "step": 1}),
        event(2, "tool/result", {"message": {
            "toolCallId": "c1", "isError": False if mutated else True,
            "content": [{"type": "text", "text": "ok" if mutated else "Error: boom\n[exit code: 1]"}]}}),
        event(3, "tool/call", {"callId": "c2", "name": "read", "arguments": '{"path":"a.txt"}',
                                "turn": 1, "step": 2}),
        event(4, "tool/result", {"message": {
            "toolCallId": "c2", "isError": False,
            "content": [{"type": "text", "text": "hello world"}]}}),
        event(5, "tool/call", {"callId": "c3", "name": "pwsh", "arguments": '{"command":"probe"}',
                                "turn": 1, "step": 3}),
        event(6, "tool/result", {"message": {
            "toolCallId": "c3", "isError": False,
            "content": [{"type": "text", "text": "Traceback (most recent call last):\n boom"}]}}),
        event(7, "tool/call", {"callId": "c4", "name": "pwsh", "arguments": '{"command":"exit2"}',
                                "turn": 1, "step": 4}),
        event(8, "tool/result", {"message": {
            "toolCallId": "c4", "isError": False,
            "content": [{"type": "text", "text": "done\n[exit code: 2]"}]}}),
        event(9, "user/message", {"content": "проверь сессию"}),
    ]
    (export_dir / "session.v1.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_audit(td):
    export_dir = td / "export"
    out_dir = td / "out"
    write_export(export_dir, mutated=MUTATE)
    r = subprocess.run([sys.executable, str(HERE / "scripts" / "scan_fail.py"),
                        "--export", str(export_dir), "--out", str(out_dir)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    c = subprocess.run([sys.executable, str(HERE / "scripts" / "classify.py"),
                        "--dir", str(out_dir), "--quiet"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    rows = json.loads((out_dir / "rows.json").read_text(encoding="utf-8")) if (out_dir / "rows.json").is_file() else []
    meta = json.loads((out_dir / "scan_meta.json").read_text(encoding="utf-8")) if (out_dir / "scan_meta.json").is_file() else {}
    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8")) if (out_dir / "summary.json").is_file() else {}
    return {"scan_rc": r.returncode, "classify_rc": c.returncode, "rows": rows,
            "meta": meta, "summary": summary}


def evaluate(res):
    rows = res["rows"]
    ids = sorted(r.get("call_id") for r in rows)
    counts = res["summary"].get("counts", {})
    return {
        "scan-exit-zero": res["scan_rc"] == 0 and res["meta"].get("calls") == 4,
        "classify-exit-zero": res["classify_rc"] == 0,
        "rows-only-failures": ids == ["c1", "c3", "c4"],
        "hard-two-soft-one": sum(1 for r in rows if r.get("kind") == "hard") == 2
                             and sum(1 for r in rows if r.get("kind") == "soft") == 1,
        "classify-strong-soft": counts.get("STRONG") == 2 and counts.get("SOFT") == 1,
        "exit-codes-and-error": any(r.get("call_id") == "c1" and r.get("is_error") for r in rows)
                               and any(r.get("call_id") == "c4" and r.get("exit_code") == 2 for r in rows),
    }


def main():
    with tempfile.TemporaryDirectory(prefix="sea_harness_") as td:
        td = Path(td)
        if MUTATE:
            base = run_audit(td / "base" if False else td)
            # в режиме мутации run_audit уже пишет испорченный экспорт
            res = evaluate(base)
            failed = [name for name, ok in res.items() if not ok]
            if failed:
                for name in failed:
                    check(name + " (mutated copy)", False, "мутация экспорта поймана")
                print("mutation red: порча экспорта покраснила проверки")
            else:
                check("mutation-not-red", False)
            return 1 if fails else 0
        res = evaluate(run_audit(td))
        for name, ok in res.items():
            check(name, ok)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
