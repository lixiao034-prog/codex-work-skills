"""Search local supplier PDFs by page. No changes to the supplier files."""
import argparse
import base64
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata

import pymupdf as pdf

ROOT = Path(os.environ.get("SUPPLIER_CATALOG_ROOT") or (Path.home() / "Desktop" / "供应商")).expanduser().absolute()
CACHE = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".cache")) / "Codex" / "supplier-catalogs" / "v1"


def catalog_files(folders):
    """Discover the current library every time, including loose PDFs and new folders."""
    root = ROOT.resolve(strict=True)
    files = set()
    for folder in folders or ["."]:
        base = (ROOT / folder).resolve(strict=True)
        if not base.is_relative_to(root):
            raise ValueError(f"超出供应商目录 {base}")
        candidates = base.rglob("*.pdf") if base.is_dir() else [base]
        for path in candidates:
            if path.suffix.lower() != ".pdf" or not path.is_file():
                continue
            rel = path.relative_to(root)
            if not folders and (rel.parts[0] == "公司图册" or
                                re.search(r"合同|发票|银行回单|营业执照", str(rel))):
                continue
            if path.resolve().is_relative_to(root):
                files.add(ROOT / rel)
    return files


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+|\u00ad|\u200b", "", text).replace("μ", "u").replace("–", "-")


def recognize(document, numbers, long_side=1900):
    """Send small JPEG batches through pipes to the built-in Windows OCR engine."""
    if os.name != "nt":
        raise RuntimeError("内置 OCR 需要 Windows，请用 --text-only 检索现有文字")
    script = Path(__file__).with_name("windows-ocr.ps1").read_text(encoding="utf-8-sig")
    payload = []
    for i in numbers:
        page = document[i]
        scale = long_side / max(page.rect.width, page.rect.height)
        pix = page.get_pixmap(matrix=pdf.Matrix(scale, scale), colorspace=pdf.csGRAY)
        payload.append(base64.b64encode(pix.tobytes("jpeg", jpg_quality=92)))
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        input=b"\n".join(payload) + b"\n", capture_output=True, timeout=120,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    lines = result.stdout.splitlines()
    if result.returncode or len(lines) != len(numbers):
        raise RuntimeError("Windows OCR 未返回完整结果，请检查中文识别组件")
    for i, line in zip(numbers, lines):
        if line.startswith(b"OK "):
            yield i, normalize(base64.b64decode(line[3:]).decode("utf-8"))


def fingerprint(path):
    stat = path.stat()
    return [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino]


def save_cache(path, data):
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(gzip.compress(json.dumps(data, ensure_ascii=False).encode(), compresslevel=3))
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def scan(path, args):
    pdf.TOOLS.mupdf_display_errors(False)
    pdf.TOOLS.mupdf_display_warnings(False)
    key = hashlib.sha256(str(path.resolve()).casefold().encode()).hexdigest()
    dest = CACHE / (key + ".json.gz")
    stamp = fingerprint(path)
    pages = None
    retried = False
    if not args.refresh and dest.exists():
        try:
            with gzip.open(dest, "rt", encoding="utf-8") as fp:
                data = json.load(fp)
            if data["file"] == stamp:
                pages = data["pages"]
                retried = data.get("retried", False)
        except (OSError, EOFError, ValueError, KeyError, TypeError):
            pass
    dirty = pages is None
    if dirty:
        with pdf.open(path) as doc:
            if doc.needs_pass:
                raise ValueError("PDF 需要密码")
            pages = [[normalize(p.get_text()), None] for p in doc]
        retried = False
    needed = [i for i, (native, ocr) in enumerate(pages)
              if ocr is None and (args.ocr_all or len(native) < 80)]
    issues = []
    retry = not retried and any(not t and o == "" for t, o in pages)
    if (needed or retry) and not args.text_only:
        try:
            with pdf.open(path) as doc:
                for n in range(0, len(needed), 20):
                    for i, text in recognize(doc, needed[n:n+20]):
                        pages[i][1] = text
                        dirty = True
                # Sparse product tables can return no characters at one image scale.
                if not retried:
                    empty = [i for i, (t, o) in enumerate(pages) if not t and o == ""]
                    if empty:
                        for side in (1180, 2600):
                            targets = [i for i in empty if not pages[i][1]]
                            for n in range(0, len(targets), 20):
                                for i, text in recognize(doc, targets[n:n+20], side):
                                    if len(text) >= 20:
                                        pages[i][1] = text
                        retried = dirty = True
        except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
            issues.append(str(exc)[:100])
    if fingerprint(path) != stamp:
        raise RuntimeError("检索时文件发生变化，请重新查此文件")
    if dirty:
        try:
            save_cache(dest, {"file": stamp, "pages": pages, "retried": retried})
        except OSError as exc:
            issues.append(f"无法缓存 {exc}")
    matches = []
    for number, (native, ocr) in enumerate(pages, 1):
        group_hits = []
        for index, regex in enumerate(args.patterns, 1):
            for source, text in (("文字", native), ("OCR", ocr or "")):
                hit = regex.search(text)
                if hit:
                    context = text[max(0, hit.start()-18):min(hit.start()+92, hit.end()+38)]
                    group_hits.append(f"[{index} {source}] {context}")
                    break
        if group_hits:
            matches.append(f"  p{number} " + "  ".join(group_hits))
    pending = [i+1 for i in needed if pages[i][1] is None]
    blank = [i+1 for i, (t, o) in enumerate(pages) if not t and o == ""]
    return matches, pending, blank, issues, len(pages), dirty


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--in", dest="folders", action="append", help="限制到指定目录或 PDF，可重复。默认递归查供应商目录和散放 PDF")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--text-only", action="store_true", help="只使用原文和已有 OCR")
    mode.add_argument("--ocr-all", action="store_true", help="补识别含有文字的图页")
    cli.add_argument("--refresh", action="store_true", help="忽略当前缓存")
    cli.add_argument("patterns", nargs="+", help="正则表达式，检索时忽略空白和大小写")
    args = cli.parse_args()
    try:
        args.patterns = [re.compile(normalize(p), re.I) for p in args.patterns]
    except re.error as exc:
        cli.error(str(exc))
    try:
        files = catalog_files(args.folders)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    if not files:
        cli.error("所选范围没有 PDF")
    total = hits = waiting = blank_count = failures = built = 0
    print(f"{ROOT}  {len(files)} 份 PDF", flush=True)
    with ProcessPoolExecutor(max_workers=min(4, len(files))) as pool:
        jobs = {pool.submit(scan, p, args): p for p in sorted(files)}
        for job in as_completed(jobs):
            name = jobs[job].relative_to(ROOT)
            try:
                matches, pending, blank, issues, count, dirty = job.result()
            except Exception as exc:
                print(f"读取失败 {name}  {str(exc)[:120]}", flush=True)
                failures += 1
                continue
            total += count
            hits += len(matches)
            waiting += len(pending)
            blank_count += len(blank)
            built += dirty
            if matches or pending or issues or (len(blank) > count / 2):
                print(name)
                for message in issues:
                    print("  注意", message)
                if pending:
                    print(f"  待识别 {len(pending)} 页，前几页 {pending[:8]}")
                if blank and not args.text_only:
                    print(f"  未提取到文字，必要时查看原图 {blank[:8]}")
                for row in matches:
                    print(row)
                sys.stdout.flush()
    print(f"共 {total} 页，命中 {hits} 页，未识别 {waiting} 页，识别后仍空白 {blank_count} 页，"
          f"读取失败 {failures} 文件，新建或更新索引 {built} 份")
    if failures or (waiting and not args.text_only):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
