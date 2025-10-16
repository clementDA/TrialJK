import re
from pathlib import Path
from typing import Dict, Optional

def split_harry_potter_books(input_path: str,
                             output_dir: Optional[str] = None,
                             encoding: str = 'utf-8') -> Dict[int, str]:
    """
    Lit le fichier input_path, cherche les séparateurs de type
    === BOOK 1 === ... === BOOK 7 === et retourne un dict {1: text1, ..., 7: text7}.
    Si output_dir est fourni, crée des fichiers book_1.txt ... book_7.txt dans ce dossier.
    """
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    text = input_path.read_text(encoding=encoding)

    # Cherche les marqueurs "=== BOOK N ===" (N entre 1 et 7) en capturant le numéro
    pattern = re.compile(r'===\s*BOOK\s+([1-7])\s*===', flags=re.IGNORECASE)
    matches = list(pattern.finditer(text))

    if not matches:
        raise ValueError("Aucun séparateur '=== BOOK N ===' trouvé dans le fichier.")

    books: Dict[int, str] = {}
    for i, m in enumerate(matches):
        num = int(m.group(1))
        start = m.end()
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        content = text[start:end].strip()
        books[num] = content

    # Optionnel: écrire chaque livre en fichier séparé
    if output_dir is not None:
        outdir = Path(output_dir)
        outdir.mkdir(parents=True, exist_ok=True)
        for num, content in books.items():
            fname = outdir / f'book_{num}.txt'
            fname.write_text(content, encoding=encoding)

    # Vérification basique : signaler si on n'a pas exactement 7 livres trouvés
    if len(books) != 7:
        print(f"Attention: {len(books)} séparateurs trouvés (attendu 7).")

    return books


def analyze_books(books: Dict[int, str]) -> Dict[int, Dict[str, int]]:
    """
    Analyse chaque texte (anglais) et retourne un dict par livre avec les indicateurs :
      - scar_touches: nombre d'occurrences où Harry touche/ressent sa cicatrice
      - hermione_but: nombre d'occurences où Hermione dit "but" (heuristique autour des dialogues)
      - dumbledore_changes: heuristique où Dumbledore décide/choisit et change le cours des événements
      - speech_counts: prise de parole approximative pour Hermione, Harry, Ron (speak_attrib_* keys)
      - snape_dark: occurrences où Snape est associé à 'mysterious'/'dark'
      - criminal_acts: occurrences de termes correspondant à actes répréhensibles (murder, steal, unforgivable curses, ...)
    """
    def count_regex(pattern: str, text: str, flags=0) -> int:
        return len(re.findall(pattern, text, flags))

    results: Dict[int, Dict[str, int]] = {}
    # precompile useful patterns (made more permissive / large context windows)

    # scar: detect many verbalizations around the scar (felt, pain, touch, burn, ache, prick, sear, twinge, smart)
    scar_regex = re.compile(
        r"\b(?:Harry(?:\s+Potter)?(?:'s)?\s*)?(?:felt|feel|feels|felt a|felt his|feel his|touch(?:es|ed|ing)?|touched|press(?:es|ed)|pressing|put(?:ting)?\s+his\s+hand\s+to|lay(?:ing)?\s+his\s+hand\s+on|rub(?:bed|bing)?|clutch(?:ed|ing)?)\b.{0,80}?\b(?:scar|mark|wound)\b|"
        r"\b(?:scar|mark|wound)\b.{0,60}?\b(?:burn(?:s|ed|ing)?|prick(?:s|ed|ing)?|sting(?:s|ed|ing)?|ache(?:s|d)?|throb(?:s|bed|bing)?|hurt(?:s|ted)?|sear(?:s|ed)?|twinge(?:s|d)?)",
        flags=re.IGNORECASE | re.DOTALL
    )

    # dialogue quotes extraction helper (keep flexible across lines)
    quote_regex = re.compile(r'["\u201c\u201d\'\u2018\u2019](.+?)["\u201c\u201d\'\u2018\u2019]', flags=re.S)

    # speech verbs kept, expand attribution window below
    speech_verbs = r'(said|replied|asked|whispered|cried|shouted|muttered|answered|added|exclaimed|observed|remarked|recalled)'

    # attribution patterns for names - increase context window to 300 chars to catch more attributions
    def count_speech_attributions(name: str, text: str) -> int:
        # name followed by colon (script-like)
        p1 = re.compile(rf'\b{name}\s*:', flags=re.IGNORECASE)
        # name within a larger window of speech verbs (either before or after)
        p2 = re.compile(
            rf'(\b{name}\b(?:[^.?!]{{0,300}}?\b{speech_verbs}\b)|\b{speech_verbs}\b(?:[^.?!]{{0,300}}?\b{name}\b))',
            flags=re.IGNORECASE | re.DOTALL
        )
        return len(p1.findall(text)) + len(p2.findall(text))

    # Dumbledore: look for Dumbledore within a larger window of decision/change verbs/nouns
    dumbledore_action_regex = re.compile(
        r'\bDumbledore\b.{0,220}?\b(?:decid(?:e|es|ed|ing)|choose(?:s|d|ing)?|order(?:s|ed)?|instruct(?:s|ed|ing)?|command(?:s|ed)?|insist(?:s|ed)?|want(?:s|ed)?|wish(?:es|ed)?|plan(?:s|ned)?|arrange(?:s|d|ing)?|redirect|alter|change|set(?:s|ting|ed)?|determine(?:s|d)?)\b',
        flags=re.IGNORECASE | re.DOTALL
    )

    # Snape/Severus proximity to mystery/dark terms - check both orders within 150 chars
    snape_dark_regex = re.compile(
        r'(?:\b(?:Snape|Severus)\b.{0,150}?\b(?:mysterious|mystery|dark|sinister|secret|shadow|ominous|grim|stern|secretive|suspicious|enigmatic|brood(?:ing)?|cold|aloof|menacing)\b|'
        r'\b(?:mysterious|mystery|dark|sinister|secret|shadow|ominous|grim|stern|secretive|suspicious|enigmatic|brood(?:ing)?|cold|aloof|menacing)\b.{0,150}?\b(?:Snape|Severus)\b)',
        flags=re.IGNORECASE | re.DOTALL
    )

    # criminal detection: strong direct crime terms + weaker verbs that require victim/context nearby
    strong_terms = [
        r'\bmurder(?:ed|s)?\b', r'\bkill(?:s|ed|ing)?\b', r'\bmurderer\b', r'\bassassin(?:s|ed)?\b',
        r'\bshoot(?:s|ed|ing)?\b', r'\bstab(?:bed|s|bing)?\b', r'\bpoison(?:ed|ing)?\b', r'\barson\b',
        r'\bburglary\b', r'\brobb(?:er|ery)\b', r'\bforgery\b', r'\brape\b',
        r'\bimperio\b', r'\bcruciatus\b', r'\bavada\s+kedavra\b', r'\bunforgivab\w*\b'
    ]
    strong_regex = re.compile('|'.join(strong_terms), flags=re.IGNORECASE)

    # weaker/action words that can be metaphorical — require a nearby "victim"/context word to count
    weak_verbs = r'(?:\battack(?:s|ed|ing)?\b|\bassault(?:s|ed|ing)?\b|\bsteal(?:s|ing)?\b|\bstole\b|\btrespass(?:es|ed)?\b|\brob(?:s|bed|bing)?\b|\bhex(?:es)?\b|\bcurse(?:s|d|ing)?\b)'
    victim_words = r'(?:\bhim\b|\bher\b|\bthem\b|\bperson\b|\bman\b|\bwoman\b|\bchild\b|\bboy\b|\bgirl\b|\bwizard\b|\bwitch\b|\bmuggle\b|\bteacher\b|\bstudent\b|\bauror\b|\bministry\b|\bDeath Eater\b)'
    weak_regex = re.compile(rf'(?:{weak_verbs}).{{0,80}}?(?:{victim_words})|(?:{victim_words}).{{0,80}}?(?:{weak_verbs})',
                            flags=re.IGNORECASE | re.DOTALL)

    for num, text in books.items():
        stats: Dict[str, int] = {}
        stats['scar_touches'] = len(scar_regex.findall(text))

        # Hermione saying "but" heuristic: look for quotes that contain "but" and Hermione nearby in a larger window
        herm_but_count = 0
        for qmatch in quote_regex.finditer(text):
            quote = qmatch.group(1)
            if re.search(r'\bbut\b', quote, flags=re.IGNORECASE):
                # check 300 chars before opening quote and after closing quote for 'Hermione' or attribution patterns
                start_idx = qmatch.start()
                end_idx = qmatch.end()
                before = text[max(0, start_idx-300):start_idx]
                after = text[end_idx:end_idx+300]
                # look for Hermione name or common attributions like 'said Hermione' / 'Hermione said'
                if re.search(r'\bHermione\b', before, flags=re.IGNORECASE) or re.search(r'\bHermione\b', after, flags=re.IGNORECASE) \
                   or re.search(r'\bsaid\s+Hermione\b', before, flags=re.IGNORECASE) or re.search(r'\bHermione\s+said\b', after, flags=re.IGNORECASE):
                    herm_but_count += 1
        stats['hermione_but'] = herm_but_count

        # Dumbledore changes heuristic
        stats['dumbledore_changes'] = len(dumbledore_action_regex.findall(text))

        # speech attributions (wider window)
        stats['speech_attrib_hermione'] = count_speech_attributions('Hermione', text)
        stats['speech_attrib_harry'] = count_speech_attributions('Harry', text)
        stats['speech_attrib_ron'] = count_speech_attributions('Ron', text)

        # Snape mysterious/dark
        stats['snape_dark'] = len(snape_dark_regex.findall(text))

        # criminal acts heuristic: count strong direct matches + weak contextual matches (weak_regex already checks victim context)
        stats['criminal_acts'] = len(strong_regex.findall(text)) + len(weak_regex.findall(text))

        results[num] = stats

    return results