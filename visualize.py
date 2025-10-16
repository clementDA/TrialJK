import base64
import re
from pathlib import Path
from typing import Dict, Any, Union

import matplotlib.pyplot as plt

METRICS = [
    ('scar_touches', 'Scar touches'),
    ('hermione_but', 'Hermione "but"'),
    ('dumbledore_changes', 'Dumbledore changes'),
    ('speech_attrib_hermione', 'Hermione speeches'),
    ('speech_attrib_harry', 'Harry speeches'),
    ('speech_attrib_ron', 'Ron speeches'),
    ('snape_dark', 'Snape mysterious/dark'),
    ('criminal_acts', 'Criminal acts'),
]

WORDS_PER_PAGE = 250
NORMALIZE_PER_PAGES = 100  # normalize per 100 pages


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _save_fig_to_file(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _count_words_in_file(path: Path) -> int:
    try:
        txt = path.read_text(encoding='utf-8')
    except Exception:
        try:
            txt = path.read_text(encoding='latin-1')
        except Exception:
            return 0
    # count word-like tokens
    return len(re.findall(r"\w+", txt))


def generate_visualization(analysis: Dict[int, Dict[str, int]], outdir: Union[str, Path]) -> Path:
    """
    Génère des graphiques PNG et une page HTML résumé (analysis.html) dans outdir.
    Ajoute graphiques normalisés par 100 pages (1 page = 250 mots).
    Retourne le chemin vers le fichier HTML généré.
    """
    out = Path(outdir)
    _ensure_dir(out)

    # try to read per-book text files (book_N.txt) in outdir to compute pages
    book_nums = sorted(analysis.keys())
    pages_per_book: Dict[int, float] = {}
    words_per_book: Dict[int, int] = {}
    for b in book_nums:
        book_file = out / f'book_{b}.txt'
        words = _count_words_in_file(book_file)
        words_per_book[b] = words
        pages = words / WORDS_PER_PAGE if words > 0 else 0.0
        pages_per_book[b] = pages

    # compute normalized metrics per 100 pages
    normalized: Dict[int, Dict[str, float]] = {}
    for b in book_nums:
        pages = pages_per_book.get(b, 0.0)
        stats = analysis[b]
        norm_stats: Dict[str, float] = {}
        for key, _ in METRICS:
            raw = float(stats.get(key, 0))
            if pages <= 0:
                norm = 0.0
            else:
                # value per NORMALIZE_PER_PAGES pages
                norm = raw / pages * NORMALIZE_PER_PAGES
            norm_stats[key] = round(norm, 2)
        normalized[b] = norm_stats

    # per-book charts (raw) - keep previous behaviour
    per_book_images = []
    for b in book_nums:
        stats = analysis[b]
        labels = [lab for _, lab in METRICS]
        values = [int(stats.get(key, 0)) for key, _ in METRICS]

        fig, ax = plt.subplots(figsize=(10, 4.5))
        bars = ax.bar(labels, values, color=plt.cm.tab20.colors)
        ax.set_title(f'Book {b} — Indicators (raw counts)')
        ax.set_ylabel('Count')
        ax.set_xticklabels(labels, rotation=30, ha='right')
        for rect in bars:
            h = rect.get_height()
            if h > 0:
                ax.annotate(str(int(h)), xy=(rect.get_x() + rect.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8)
        img_path = out / f'book_{b}.png'
        _save_fig_to_file(fig, img_path)
        per_book_images.append(img_path)

    # per-book normalized charts
    per_book_norm_images = []
    for b in book_nums:
        stats = normalized[b]
        labels = [lab for _, lab in METRICS]
        values = [stats.get(key, 0.0) for key, _ in METRICS]

        fig, ax = plt.subplots(figsize=(10, 4.5))
        bars = ax.bar(labels, values, color=plt.cm.tab10.colors)
        ax.set_title(f'Book {b} — Indicators (per {NORMALIZE_PER_PAGES} pages)')
        ax.set_ylabel(f'Count per {NORMALIZE_PER_PAGES} pages')
        ax.set_xticklabels(labels, rotation=30, ha='right')
        for rect in bars:
            h = rect.get_height()
            if h > 0:
                ax.annotate(str(h), xy=(rect.get_x() + rect.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8)
        img_path = out / f'book_{b}_normalized.png'
        _save_fig_to_file(fig, img_path)
        per_book_norm_images.append(img_path)

    # per-metric across books charts (raw)
    metric_images = []
    for key, label in METRICS:
        values = [int(analysis[b].get(key, 0)) for b in book_nums]
        fig, ax = plt.subplots(figsize=(8, 4))
        bars = ax.bar([str(b) for b in book_nums], values, color='C1')
        ax.set_title(f'{label} across Books (raw)')
        ax.set_xlabel('Book')
        ax.set_ylabel('Count')
        for rect in bars:
            h = rect.get_height()
            if h > 0:
                ax.annotate(str(int(h)), xy=(rect.get_x() + rect.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8)
        img_path = out / f'metric_{key}.png'
        _save_fig_to_file(fig, img_path)
        metric_images.append(img_path)

    # per-metric normalized across books
    metric_norm_images = []
    for key, label in METRICS:
        values = [normalized[b].get(key, 0.0) for b in book_nums]
        fig, ax = plt.subplots(figsize=(8, 4))
        bars = ax.bar([str(b) for b in book_nums], values, color='C2')
        ax.set_title(f'{label} across Books (per {NORMALIZE_PER_PAGES} pages)')
        ax.set_xlabel('Book')
        ax.set_ylabel(f'Count per {NORMALIZE_PER_PAGES} pages')
        for rect in bars:
            h = rect.get_height()
            if h > 0:
                ax.annotate(str(h), xy=(rect.get_x() + rect.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8)
        img_path = out / f'metric_{key}_normalized.png'
        _save_fig_to_file(fig, img_path)
        metric_norm_images.append(img_path)

    # build HTML with embedded images (base64)
    html_path = out / 'analysis.html'
    with html_path.open('w', encoding='utf-8') as f:
        f.write('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>Harry Potter Analysis</title>\n')
        f.write('<style>body{font-family:Arial,Helvetica,sans-serif;margin:20px} h2{margin-top:32px} img{max-width:100%;height:auto;border:1px solid #ccc;padding:4px;background:#fff} table{border-collapse:collapse} th,td{padding:6px;border:1px solid #ccc}</style>\n')
        f.write('</head><body>\n')
        f.write('<h1>Harry Potter — Per-book analysis</h1>\n')
        f.write('<p>Generated charts for each book and for each metric across all books. Normalized charts show counts per {} pages (1 page = {} words).</p>\n'.format(NORMALIZE_PER_PAGES, WORDS_PER_PAGE))

        f.write('<h2>Per-book charts (raw)</h2>\n')
        for img in per_book_images:
            b = img.stem.split('_')[-1]
            with img.open('rb') as fh:
                b64 = base64.b64encode(fh.read()).decode('ascii')
            f.write(f'<h3>Book {b}</h3>\n')
            f.write(f'<img src="data:image/png;base64,{b64}" alt="Book {b} chart"/>\n')

        f.write('<h2>Per-book charts (normalized)</h2>\n')
        for img in per_book_norm_images:
            b = img.stem.split('_')[1]  # book_{b}_normalized
            with img.open('rb') as fh:
                b64 = base64.b64encode(fh.read()).decode('ascii')
            f.write(f'<h3>Book {b} (per {NORMALIZE_PER_PAGES} pages)</h3>\n')
            f.write(f'<img src="data:image/png;base64,{b64}" alt="Book {b} normalized chart"/>\n')

        f.write('<h2>Per-metric across books (raw)</h2>\n')
        for img in metric_images:
            key = img.stem.replace('metric_', '')
            with img.open('rb') as fh:
                b64 = base64.b64encode(fh.read()).decode('ascii')
            label = next((lab for k, lab in METRICS if k == key), key)
            f.write(f'<h3>{label}</h3>\n')
            f.write(f'<img src="data:image/png;base64,{b64}" alt="{label} across books"/>\n')

        f.write('<h2>Per-metric across books (normalized)</h2>\n')
        for img in metric_norm_images:
            key = img.stem.replace('metric_', '').replace('_normalized', '')
            with img.open('rb') as fh:
                b64 = base64.b64encode(fh.read()).decode('ascii')
            label = next((lab for k, lab in METRICS if k == key), key)
            f.write(f'<h3>{label} (per {NORMALIZE_PER_PAGES} pages)</h3>\n')
            f.write(f'<img src="data:image/png;base64,{b64}" alt="{label} normalized across books"/>\n')

        # summary table with pages and normalized values
        f.write('<h2>Summary table (raw counts, pages, normalized per {} pages)</h2>\n'.format(NORMALIZE_PER_PAGES))
        headers = ['Book', 'Words', 'Pages'] + [lab for _, lab in METRICS] + [f'{lab} (per {NORMALIZE_PER_PAGES}p)' for _, lab in METRICS]
        f.write('<table>\n')
        f.write('<tr>' + ''.join(f'<th>{h}</th>' for h in headers) + '</tr>\n')
        for b in book_nums:
            stats = analysis[b]
            wordcount = int(words_per_book.get(b, 0))
            pages = round(pages_per_book.get(b, 0.0), 2)
            raw_vals = [str(int(stats.get(k, 0))) for k, _ in METRICS]
            norm_vals = [str(normalized[b].get(k, 0.0)) for k, _ in METRICS]
            row = [str(b), str(wordcount), str(pages)] + raw_vals + norm_vals
            f.write('<tr>' + ''.join(f'<td>{c}</td>' for c in row) + '</tr>\n')
        f.write('</table>\n')

        f.write('</body></html>\n')

    return html_path