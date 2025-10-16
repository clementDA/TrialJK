import argparse
from pathlib import Path
from split_books import split_harry_potter_books, analyze_books
from visualize import generate_visualization

def print_table(results):
    headers = [
        "Book", "ScarTouches", "HermioneBut", "DumbledoreChanges",
        "HermioneSp", "HarrySp", "RonSp", "SnapeDark", "CriminalActs"
    ]
    col_widths = [max(len(h), 12) for h in headers]
    # header
    line = " | ".join(h.ljust(w) for h, w in zip(headers, col_widths))
    sep = "-+-".join("-" * w for w in col_widths)
    print(line)
    print(sep)
    # rows sorted by book
    for b in sorted(results.keys()):
        s = results[b]
        row = [
            str(b),
            str(s.get('scar_touches', 0)),
            str(s.get('hermione_but', 0)),
            str(s.get('dumbledore_changes', 0)),
            str(s.get('speech_attrib_hermione', 0)),
            str(s.get('speech_attrib_harry', 0)),
            str(s.get('speech_attrib_ron', 0)),
            str(s.get('snape_dark', 0)),
            str(s.get('criminal_acts', 0)),
        ]
        print(" | ".join(val.ljust(w) for val, w in zip(row, col_widths)))

def main() -> None:
    parser = argparse.ArgumentParser(description="Split Harry Potter combined text into 7 books and analyze.")
    default_input = r"d:\epsi\workshop2\TrialJK\text\Harry_Potter_all_books_preprocessed.txt"
    default_output = r"d:\epsi\workshop2\TrialJK\text\books"
    parser.add_argument("--input", "-i", default=default_input, help="Path to combined text file")
    parser.add_argument("--output", "-o", default=default_output, help="Directory to write individual books (optional)")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = args.output

    try:
        books = split_harry_potter_books(str(input_path), output_dir=output_dir)
    except Exception as e:
        print(f"Erreur: {e}")
        return

    print("Livres extraits :", sorted(books.keys()))

    analysis = analyze_books(books)
    print("\nAnalyse par livre :\n")
    print_table(analysis)

    # generate visualization page (HTML + PNGs)
    html_path = generate_visualization(analysis, output_dir)
    print(f"\nVisualizations generated: {html_path}")

if __name__ == "__main__":
    main()