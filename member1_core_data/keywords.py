"""Automatic keyword extraction (pure Python, no GUI).

extract_keywords(text, top_n) ranks single words and two-word phrases by
frequency (TF).  Words in headings count extra.  Markdown syntax, code,
links, image tags and the [flow]/[math] shortcodes are ignored.
"""
import re
from collections import Counter

STOPWORDS = frozenset("""
a about above after again against all also am an and any are aren't as at be because been
before being below between both but by can can't cannot could couldn't did didn't do does
doesn't doing don't down during each either else even ever every few for from further get
gets got had hadn't has hasn't have haven't having he he'd he'll he's her here here's hers
herself him himself his how how's however i i'd i'll i'm i've if in into is isn't it it's
its itself just let's like many may me might more most much must mustn't my myself no nor
not now of off on once one only onto or other ought our ours ourselves out over own per
rather same shall shan't she she'd she'll she's should shouldn't since so some such than
that that's the their theirs them themselves then there there's these they they'd they'll
they're they've this those through thus to too under until up upon us use used uses using
very via was wasn't we we'd we'll we're we've were weren't what what's when when's where
where's whether which while who who's whom whose why why's will with within without won't
would wouldn't yet you you'd you'll you're you've your yours yourself yourselves
""".split())

_CODE_BLOCK = re.compile(r"```.*?```", re.DOTALL)
_INLINE_CODE = re.compile(r"`[^`]*`")
_SHORTCODE = re.compile(r"\[/?(?:flow|math)\]", re.IGNORECASE)
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(r"https?://\S+")
_HTML_TAG = re.compile(r"<[^>]+>")
_TOKEN = re.compile(r"[^\W\d_][\w'-]*", re.UNICODE)
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$", re.MULTILINE)

HEADING_WEIGHT = 3      # a word in a heading counts like 3 normal occurrences
MIN_WORD_LENGTH = 3


def _clean(text):
    text = _CODE_BLOCK.sub(" ", text)
    text = _INLINE_CODE.sub(" ", text)
    text = _IMAGE.sub(" ", text)
    text = _LINK.sub(r"\1", text)
    text = _URL.sub(" ", text)
    text = _SHORTCODE.sub(" ", text)
    return _HTML_TAG.sub(" ", text)


def _tokens(text):
    """Lower-case word tokens (apostrophes/hyphens kept inside words)."""
    return [t.lower().strip("'-") for t in _TOKEN.findall(text)]


def _is_keyword_token(token):
    return len(token) >= MIN_WORD_LENGTH and token not in STOPWORDS


def extract_keywords(text, top_n=8):
    """Return up to `top_n` keywords / key phrases (most important first)."""
    if not text or not text.strip() or top_n <= 0:
        return []

    cleaned = _clean(text)
    heading_text = "\n".join(_HEADING.findall(cleaned))   # one heading per line: no phrase across headings

    scores = Counter()
    # Split into sentences/lines so phrases never span a full stop or line break.
    for chunk, weight in ((cleaned, 1), (heading_text, HEADING_WEIGHT - 1)):
        if weight <= 0 or not chunk.strip():
            continue
        for part in re.split(r"[.!?;:\n,()\[\]{}\"|]+", chunk):
            tokens = _tokens(part)
            good = [t if _is_keyword_token(t) else None for t in tokens]
            for token in good:
                if token:
                    scores[token] += weight
            for first, second in zip(good, good[1:]):
                if first and second and first != second:
                    scores[f"{first} {second}"] += weight

    if not scores:
        return []

    # A phrase only counts if it repeats (or is in a heading); otherwise it is noise.
    singles = {k: v for k, v in scores.items() if " " not in k}
    phrases = {k: v for k, v in scores.items() if " " in k and v >= 2}

    candidates = Counter(singles)
    for phrase, count in phrases.items():
        candidates[phrase] = count + 0.5          # prefer a phrase over its own words on ties
        for word in phrase.split():               # the phrase explains its words
            if word in candidates:
                candidates[word] -= count * 0.9

    ranked = sorted(
        (item for item in candidates.items() if item[1] > 0),
        key=lambda item: (-item[1], item[0]),
    )

    result = []
    for term, _score in ranked:
        # skip a single word already inside a chosen phrase (and the reverse)
        if any(term in chosen.split() or (" " in term and chosen in term.split())
               for chosen in result):
            continue
        result.append(term)
        if len(result) >= top_n:
            break
    return result


def keywords_to_string(keywords):
    """Join keywords for storage, e.g. 'machine learning, dataset, bias'."""
    return ", ".join(keywords)


def keywords_from_string(value):
    """Inverse of keywords_to_string (None / '' -> []). Removes duplicates, keeps order."""
    seen, result = set(), []
    for item in (value or "").split(","):
        item = item.strip()
        if item and item.lower() not in seen:
            seen.add(item.lower())
            result.append(item)
    return result
