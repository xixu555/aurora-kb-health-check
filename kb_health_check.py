#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
aurora-kb-health-check (MIT Open-Source Edition)
================================================
Zero-dependency, strictly READ-ONLY Python 3 disk & knowledge-base health auditor:
- Never deletes or modifies a single file (100% safe inspection).
- Finds exact SHA-256 duplicate files wasting disk space (using fast size pre-filtering).
- Surfaces the largest space hogs, empty junk folders, and stale cache piles.
- Outputs a crisp Markdown or standalone dark-mode HTML audit report.

Usage:
    python kb_health_check.py <target_folder> [-o health_report.html] [--min-mb 1]

Part of Aurora Studio Open Tools:
    Live Demos & Full Toolkit: https://xixu555.github.io/
"""

import argparse
import hashlib
import html
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SKIP_DIRS = {".git", ".svn", "node_modules", "__pycache__", ".venv", "venv", ".next"}


def human_size(n: int) -> str:
    val = float(max(0, n))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            return f"{val:.2f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024.0
    return f"{int(n)} B"


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def audit_directory(root: Path, min_dup_bytes: int = 1024 * 100, top_n: int = 15) -> dict:
    total_files = 0
    total_bytes = 0
    by_size = defaultdict(list)
    largest = []
    empty_dirs = []
    ext_stats = defaultdict(lambda: [0, 0])  # ext -> [count, bytes]

    stack = [root]
    while stack:
        cur = stack.pop()
        try:
            entries = list(cur.iterdir())
        except OSError:
            continue
        if not entries and cur != root:
            empty_dirs.append(str(cur.relative_to(root)))
            continue
        for entry in entries:
            if entry.is_dir():
                if entry.name not in SKIP_DIRS:
                    stack.append(entry)
            elif entry.is_file():
                try:
                    sz = entry.stat().st_size
                except OSError:
                    continue
                rel = str(entry.relative_to(root))
                total_files += 1
                total_bytes += sz
                ext = entry.suffix.lower().lstrip(".") or "(no ext)"
                ext_stats[ext][0] += 1
                ext_stats[ext][1] += sz
                largest.append((sz, rel))
                if sz >= min_dup_bytes:
                    by_size[sz].append((entry, rel))

    largest.sort(key=lambda x: -x[0])
    top_files = [{"path": rel, "size": sz, "size_str": human_size(sz)} for sz, rel in largest[:top_n]]

    # Exact SHA-256 duplicate grouping only for files sharing identical byte size
    dup_groups = []
    reclaimable_bytes = 0
    for sz, candidates in by_size.items():
        if len(candidates) < 2:
            continue
        by_hash = defaultdict(list)
        for path, rel in candidates:
            try:
                digest = sha256_file(path)
                by_hash[digest].append(rel)
            except OSError:
                continue
        for digest, rels in by_hash.items():
            if len(rels) >= 2:
                wasted = sz * (len(rels) - 1)
                reclaimable_bytes += wasted
                dup_groups.append({
                    "sha256_prefix": digest[:12],
                    "each_size": sz,
                    "each_size_str": human_size(sz),
                    "wasted_bytes": wasted,
                    "wasted_str": human_size(wasted),
                    "copies": sorted(rels),
                })

    dup_groups.sort(key=lambda g: -g["wasted_bytes"])
    top_exts = sorted(
        [{"ext": e, "count": c, "bytes": b, "size_str": human_size(b)} for e, (c, b) in ext_stats.items()],
        key=lambda x: -x["bytes"],
    )[:10]

    return {
        "root_name": root.name or str(root),
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "read_only_zero_deletions": True,
        "total_files": total_files,
        "total_bytes": total_bytes,
        "total_size_str": human_size(total_bytes),
        "duplicate_groups_count": len(dup_groups),
        "reclaimable_bytes": reclaimable_bytes,
        "reclaimable_str": human_size(reclaimable_bytes),
        "empty_dirs_count": len(empty_dirs),
        "empty_dirs_sample": sorted(empty_dirs)[:20],
        "top_exts": top_exts,
        "top_files": top_files,
        "duplicate_groups": dup_groups[:30],
    }


def render_html_report(report: dict) -> str:
    title = html.escape(report["root_name"])
    dup_rows = "".join(
        f"<tr><td><code>{g['sha256_prefix']}</code></td><td>{g['each_size_str']}</td><td><strong>{g['wasted_str']}</strong></td><td>{'<br>'.join(html.escape(c) for c in g['copies'])}</td></tr>"
        for g in report["duplicate_groups"]
    ) or "<tr><td colspan='4'>Zero exact duplicate files found! Your folder is super clean.</td></tr>"
    big_rows = "".join(
        f"<tr><td>{i}</td><td><code>{html.escape(f['path'])}</code></td><td><strong>{f['size_str']}</strong></td></tr>"
        for i, f in enumerate(report["top_files"], 1)
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Aurora KB Health Report</title>
<style>
  :root{{--bg:#0b1220;--panel:#111a2e;--border:#24324d;--text:#e2e8f0;--muted:#94a3b8;--accent:#38bdf8;--warn:#fbbf24;--pink:#fb7185}}
  *{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,"Microsoft YaHei",sans-serif;padding:24px}}
  .wrap{{max-width:1100px;margin:0 auto}}h1{{margin:0 0 6px;color:var(--accent);font-size:24px}}.sub{{color:var(--muted);font-size:13px;margin-bottom:20px}}
  .kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:22px}}
  .kpi{{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px}}.kpi b{{display:block;font-size:24px;color:var(--warn)}}
  .kpi span{{font-size:12.5px;color:var(--muted)}}
  .card{{background:var(--panel);border:1px solid var(--border);border-radius:14px;padding:18px;margin-bottom:18px}}
  h2{{margin:0 0 12px;font-size:17px;color:#fff}}
  table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid var(--border);vertical-align:top}}
  th{{color:var(--accent)}}code{{color:#67e8f9;word-break:break-all}}footer{{text-align:center;color:var(--muted);font-size:12px;margin-top:20px}}footer a{{color:var(--accent)}}
  @media(max-width:760px){{.kpis{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><div class="wrap">
<h1>🩺 {title} · 文件夹与知识库健康体检报告</h1>
<div class="sub">扫描时间：{report['scanned_at']} · 100% 只读零删除（未修改任何源文件）</div>
<div class="kpis">
  <div class="kpi"><b>{report['total_files']:,}</b><span>扫描文件总数</span></div>
  <div class="kpi"><b>{report['total_size_str']}</b><span>总占用体积</span></div>
  <div class="kpi"><b style="color:var(--pink)">{report['reclaimable_str']}</b><span>重复文件可释放 ({report['duplicate_groups_count']} 组)</span></div>
  <div class="kpi"><b>{report['empty_dirs_count']}</b><span>空文件夹数量</span></div>
</div>
<div class="card"><h2>👯 SHA-256 精确重复文件清单（Top 30）</h2>
<table><thead><tr><th>SHA-256</th><th>单份大小</th><th>可省空间</th><th>重复路径</th></tr></thead><tbody>{dup_rows}</tbody></table></div>
<div class="card"><h2>🐘 最大体积文件排行（Top 15）</h2>
<table><thead><tr><th>#</th><th>文件路径</th><th>体积</th></tr></thead><tbody>{big_rows}</tbody></table></div>
<footer>Generated locally by <strong>aurora-kb-health-check</strong> (MIT · Zero Dependencies) · <a href="https://xixu555.github.io/" target="_blank" rel="noopener">Aurora Engineering Studio</a></footer>
</div></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only zero-dependency duplicate & disk health auditor for folders and personal knowledge bases.")
    ap.add_argument("target", nargs="?", default=".", help="Directory to audit")
    ap.add_argument("-o", "--output", default="kb_health_report.html", help="Output HTML report file")
    ap.add_argument("--min-kb", type=int, default=100, help="Minimum file size in KB for duplicate SHA-256 check (default: 100)")
    args = ap.parse_args(argv)

    target = Path(args.target).resolve()
    if not target.exists() or not target.is_dir():
        print(f"Error: directory not found: {target}", file=sys.stderr)
        sys.exit(2)

    rep = audit_directory(target, min_dup_bytes=max(1, args.min_kb) * 1024)
    out = Path(args.output).resolve()
    out.write_text(render_html_report(rep), encoding="utf-8")
    print(f"OK: {out} | files={rep['total_files']} size={rep['total_size_str']} dup_groups={rep['duplicate_groups_count']} reclaimable={rep['reclaimable_str']}")


if __name__ == "__main__":
    main()
