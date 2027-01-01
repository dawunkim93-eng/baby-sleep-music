#!/usr/bin/env python3
"""8-week theme rotation for Lullaby Moon uploads (Tue & Fri).

Each theme maps to a thumbnail look, title keywords, hashtags and a suggested
musical variation. `visual` selects the background generator in theme_thumb.py.
"""
THEMES = {
    "starry-night": {
        "week": 1, "visual": "nightsky", "seed": 7,
        "title_ko": "별빛 자장가", "title_en": "STARRY NIGHT LULLABY",
        "badge": "60 MIN", "moon": (0.72, 0.38, 0.20),
        "hashtags": ["#별빛자장가", "#밤하늘", "#starrynight", "#nightroutine"],
        "music": {"tempo": 68, "key": "C"},
    },
    "cloud-nap": {
        "week": 2, "visual": "nightsky", "seed": 12,
        "title_ko": "구름 자장가", "title_en": "CLOUD NAP LULLABY",
        "badge": "60 MIN", "moon": (0.70, 0.34, 0.22),
        "hashtags": ["#구름자장가", "#포근한밤", "#clouds", "#cozy"],
        "music": {"tempo": 64, "key": "F"},
    },
    "bear-night": {
        "week": 3, "visual": "nightsky", "seed": 21,
        "title_ko": "곰돌이 자장가", "title_en": "LITTLE BEAR LULLABY",
        "badge": "60 MIN", "moon": (0.74, 0.40, 0.19),
        "hashtags": ["#곰돌이자장가", "#아기곰", "#bear", "#cute"],
        "music": {"tempo": 66, "key": "G"},
    },
    "moonlit-forest": {
        "week": 4, "visual": "nightsky", "seed": 33,
        "title_ko": "숲속 자장가", "title_en": "MOONLIT FOREST LULLABY",
        "badge": "60 MIN", "moon": (0.76, 0.30, 0.18),
        "hashtags": ["#숲속자장가", "#달빛숲", "#forest", "#moonlight"],
        "music": {"tempo": 62, "key": "D"},
    },
    "rainy-night": {
        "week": 5, "visual": "nightsky", "seed": 44,
        "title_ko": "빗소리 자장가", "title_en": "RAINY NIGHT LULLABY",
        "badge": "60 MIN", "moon": (0.70, 0.42, 0.18),
        "hashtags": ["#빗소리자장가", "#비오는밤", "#rain", "#rainsounds"],
        "music": {"tempo": 60, "key": "A"},
    },
    "space-journey": {
        "week": 6, "visual": "nightsky", "seed": 55,
        "title_ko": "우주 자장가", "title_en": "SPACE JOURNEY LULLABY",
        "badge": "60 MIN", "moon": (0.66, 0.36, 0.17),
        "hashtags": ["#우주자장가", "#space", "#cosmic", "#dreamy"],
        "music": {"tempo": 58, "key": "E"},
    },
    "spring-night": {
        "week": 7, "visual": "nightsky", "seed": 66,
        "title_ko": "봄밤 자장가", "title_en": "SPRING NIGHT LULLABY",
        "badge": "60 MIN", "moon": (0.73, 0.33, 0.19),
        "hashtags": ["#봄밤자장가", "#spring", "#flower", "#blossom"],
        "music": {"tempo": 64, "key": "G"},
    },
    "snowy-night": {
        "week": 8, "visual": "nightsky", "seed": 77,
        "title_ko": "겨울 자장가", "title_en": "SNOWY NIGHT LULLABY",
        "badge": "60 MIN", "moon": (0.71, 0.37, 0.20),
        "hashtags": ["#겨울자장가", "#눈오는밤", "#snow", "#winter"],
        "music": {"tempo": 62, "key": "F"},
    },
}

BASE_TAGS = [
    "#아기수면음악", "#자장가", "#수면피아노", "#태교음악",
    "#babysleep", "#lullaby", "#sleepmusic", "#piano", "#calmmusic",
]


def theme(slug):
    if slug not in THEMES:
        raise KeyError(f"unknown theme {slug!r}")
    return THEMES[slug]


def hashtags(slug, limit=None):
    t = theme(slug)
    tags = BASE_TAGS + t["hashtags"]
    return tags[:limit] if limit else tags


if __name__ == "__main__":
    for slug, t in THEMES.items():
        print(f"W{t['week']:02d} {slug:16s} {t['title_ko']} / {t['title_en']}")
