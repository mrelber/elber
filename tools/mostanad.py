#!/usr/bin/env python3
"""ابزار مدیریت پروژهٔ مستند: new، ingest، verify، status (بدون وابستگی)."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FOLDERS = ["01_research", "02_preproduction", "03_footage", "04_audio",
           "05_archive", "06_edit", "07_delivery", "checklists"]
# هر قالب در کدام پوشهٔ پروژه قرار می‌گیرد
PLACES = {
    "pitch.md": "01_research", "fact-check.csv": "01_research",
    "treatment.md": "02_preproduction", "interview.md": "02_preproduction",
    "consent-form.md": "02_preproduction", "budget.csv": "02_preproduction",
    "schedule.csv": "02_preproduction", "shot-list.csv": "02_preproduction",
    "archive-rights.csv": "05_archive",
}
MANIFEST = "manifest.csv"
FIELDS = ["path", "size", "sha256", "ingested_at"]
CHUNK = 4 * 1024 * 1024


class ToolError(Exception):
    pass


def check_name(value, what):
    if not re.fullmatch(r"[\w][\w-]*", value):
        raise ToolError(f"{what} فقط می‌تواند حرف، عدد، - و _ داشته باشد: {value}")
    return value


def find_project(root, name):
    project = Path(root) / check_name(name, "نام پروژه")
    if not (project / "project.json").is_file():
        raise ToolError(f"پروژه پیدا نشد: {project}")
    return project


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(project):
    path = project / "03_footage" / MANIFEST
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def append_manifest(project, row):
    path = project / "03_footage" / MANIFEST
    is_new = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def new(root, name, title=None):
    project = Path(root) / check_name(name, "نام پروژه")
    if project.exists():
        raise ToolError(f"این پوشه از قبل وجود دارد: {project}")
    title = title or name
    today = dt.date.today().isoformat()
    for folder in FOLDERS:
        (project / folder).mkdir(parents=True)
    for filename, folder in PLACES.items():
        text = (REPO / "templates" / filename).read_bytes().decode("utf-8")
        text = text.replace("{{TITLE}}", title).replace("{{DATE}}", today)
        (project / folder / filename).write_bytes(text.encode("utf-8"))
    for source in sorted((REPO / "checklists").glob("*.md")):
        (project / "checklists" / source.name).write_bytes(source.read_bytes())
    (project / "project.json").write_text(
        json.dumps({"title": title, "created": today}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    return project


def copy_verified(source, target):
    """کپی در فایل موقت، بررسی هش از روی دیسک، سپس نام‌گذاری نهایی."""
    partial = target.with_name(target.name + ".partial")
    digest = hashlib.sha256()
    try:
        with open(source, "rb") as src, open(partial, "wb") as dst:
            while chunk := src.read(CHUNK):
                digest.update(chunk)
                dst.write(chunk)
            dst.flush()
            os.fsync(dst.fileno())
        if sha256(partial) != digest.hexdigest():
            raise ToolError(f"کپی سالم نیست: {source}")
        stat = source.stat()
        os.utime(partial, (stat.st_atime, stat.st_mtime))
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return digest.hexdigest()


def ingest(root, name, source, label):
    project = find_project(root, name)
    source = Path(source).resolve()
    if not source.is_dir():
        raise ToolError(f"پوشهٔ مبدأ پیدا نشد: {source}")
    footage = (project / "03_footage").resolve()
    if source == footage or source in footage.parents or footage in source.parents:
        raise ToolError("مبدأ و پوشهٔ راش‌ها نباید داخل یکدیگر باشند.")
    folder = footage / f"{dt.date.today().isoformat()}_{check_name(label, 'برچسب')}"
    known = {row["sha256"] for row in read_manifest(project)
             if (footage / row["path"]).is_file()}
    copied = skipped = 0
    for item in sorted(source.rglob("*")):
        relative = item.relative_to(source)
        if (item.is_symlink() or not item.is_file()
                or any(part.startswith(".") for part in relative.parts)):
            continue
        if sha256(item) in known:
            skipped += 1
            continue
        target = folder / relative
        number = 2
        while target.exists():  # هرگز فایل موجود را بازنویسی نکن
            target = folder / relative.with_name(f"{relative.stem}_{number}{relative.suffix}")
            number += 1
        target.parent.mkdir(parents=True, exist_ok=True)
        checksum = copy_verified(item, target)
        append_manifest(project, {
            "path": target.relative_to(footage).as_posix(),
            "size": target.stat().st_size, "sha256": checksum,
            "ingested_at": dt.datetime.now().isoformat(timespec="seconds")})
        known.add(checksum)
        copied += 1
    return copied, skipped


def verify(root, name):
    project = find_project(root, name)
    rows = read_manifest(project)
    problems = []
    for row in rows:
        path = project / "03_footage" / row["path"]
        if not path.is_file():
            problems.append(f"گم شده: {row['path']}")
        elif sha256(path) != row["sha256"]:
            problems.append(f"تغییر کرده یا خراب است: {row['path']}")
    return len(rows), problems


def number(value):
    value = (value or "").strip().replace(",", "").replace("٬", "").replace("٫", ".")
    try:
        return float(value) if value else 0.0  # float رقم‌های فارسی را هم می‌پذیرد
    except ValueError:
        raise ToolError(f"عدد نامعتبر در بودجه: {value}") from None


def status(root, name):
    project = find_project(root, name)
    info = json.loads((project / "project.json").read_text(encoding="utf-8"))
    lines = [f"مستند: {info['title']}", "", "چک‌لیست‌ها:"]
    for path in sorted((project / "checklists").glob("*.md")):
        marks = re.findall(r"^\s*- \[([ xX])\]", path.read_text(encoding="utf-8"), re.M)
        done = sum(mark != " " for mark in marks)
        lines.append(f"  {path.stem}: {done} از {len(marks)}")
    rows = read_manifest(project)
    size = sum(int(row["size"]) for row in rows) / 1e9
    lines += ["", f"راش: {len(rows)} فایل، {size:.2f} گیگابایت"]
    with open(project / "02_preproduction" / "budget.csv",
              encoding="utf-8-sig", newline="") as f:
        budget = list(csv.DictReader(f))
    planned = sum(number(row.get("برآورد")) for row in budget)
    actual = sum(number(row.get("هزینه واقعی")) for row in budget)
    lines.append(f"بودجه: برآورد {planned:,.0f}، هزینه‌شده {actual:,.0f}، "
                 f"مانده {planned - actual:,.0f}")
    return "\n".join(lines)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="ابزار مدیریت پروژهٔ مستند")
    parser.add_argument("--root", default=REPO / "projects", help="پوشهٔ نگهداری پروژه‌ها")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("new", help="ساخت پروژهٔ تازه")
    p.add_argument("name")
    p.add_argument("--title")
    p = commands.add_parser("ingest", help="کپی راش با بررسی سلامت")
    p.add_argument("name")
    p.add_argument("source")
    p.add_argument("--label", default="card", help="مثلاً cam-a")
    p = commands.add_parser("verify", help="بررسی سلامت راش‌ها")
    p.add_argument("name")
    p = commands.add_parser("status", help="گزارش پروژه")
    p.add_argument("name")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            print(f"ساخته شد: {new(args.root, args.name, args.title)}")
        elif args.command == "ingest":
            copied, skipped = ingest(args.root, args.name, args.source, args.label)
            print(f"کپی و بررسی شد: {copied} فایل. تکراری: {skipped} فایل.")
        elif args.command == "verify":
            total, problems = verify(args.root, args.name)
            print("\n".join(problems) if problems else f"هر {total} فایل سالم است.")
            return 1 if problems else 0
        else:
            print(status(args.root, args.name))
    except (ToolError, OSError) as error:
        print(f"خطا: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
