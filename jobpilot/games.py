"""Game discovery is separate from saved delivery rules. Only explicit game queries expand."""

from functools import lru_cache
import re
from .catalog import GAME_BOARDS

ENGINES = {
    "Unity": r"\bunity(?:\s*3d)?\b(?!\s+of\b)",
    "Godot": r"\b(?:godot(?:\s*[34])?|gdscript)\b",
    "Unreal": r"\b(?:unreal(?:\s+engine)?(?:\s*[45])?|ue[45])\b",
}
DEV = r"\b(?:developer[s]?|dev|devs|engineers?|programmers?|programming|programador(?:a|es|as)?|desenvolvedor(?:a|es|as)?|engenheir[ao]s?|programacao|desenvolvimento)\b"
GAMING = r"\b(?:games?|gaming|gameplay|gamedev|jogos?|videogames?|video games?|gameplaytech|gameplaytools|gameplayprogrammer)\b"
ART = r"\b(?:concept|technical|environment|character|3d|2d|tech|vfx|ui|lighting|rigging|animation|fx) (?:artist|art|animator|director|lead|designer)\b|\b(?:animator|rigger|sound designer|artista tecnic[oa]|artista [23]d|artista de personagens|level artist|audio designer|animador[a]?)\b"
DESIGN = r"\b(?:(?:game|gameplay|systems?|combat|economy|narrative|level|quest|mission|world|technical|content|puzzle) design(?:er)?s?|design(?:er)? de (?:jogos|games|fases|niveis)|combat designer)\b"
QA = r"\b(?:qa|sdet|quality assurance|teste[rs]?|playtester|test engineer|quality analyst|quality engineer|testing|testes|testador[a]?)\b"
EXCLUDE = r"\b(?:recruiter|recrutador[a]?|business development|sales|account executive|customer success|marketing|advocate|relations|solutions sales|security engineer|network engineer|enterprise|cloud engineer|devops|site reliability|data engineer|web developer|developer advocate|it support|casino dealer)\b"
TECH = r"\b(?:gameplay|game dev|game programming|game development|engine programmer|rendering|graphics programmer|shader|shaders|videogames|desenvolvimento de jogos|multiplayer|game mechanics|games programming)\b"
EXPLICIT = {
    "all": (
        "games",
        "jogos",
        "gamedev",
        "game dev",
        "vagas de jogos",
        "gamedev jobs",
        "game jobs",
        "game",
        "jogos digitais",
        "gaming",
    ),
    "dev": (
        "game programmer",
        "game programming",
        "game development",
        "game developer",
        "game engineer",
        "games programmer",
        "games developer",
        "video game developer",
        "gameplay developer",
        "gameplay engineer",
        "gameplay programmer",
        "gameplay",
        "programacao de jogos",
        "desenvolvimento de jogos",
        "desenvolvedor de jogos",
        "desenvolvedora de jogos",
        "desenvolvedor de games",
        "desenvolvedora de games",
        "programador de jogos",
        "programadora de jogos",
        "programador de games",
        "programadora de games",
        "programador de gameplay",
        "desenvolvedor jogos",
        "programador jogos",
        "programador de jogo",
        "desenvolvedor de jogo",
    ),
    "design": (
        "game designer",
        "game design",
        "designer de jogos",
        "designer de games",
        "design de jogos",
    ),
    "qa": (
        "game qa",
        "qa de jogos",
        "qa de games",
        "game tester",
        "testador de jogos",
        "tester de jogos",
        "qa games",
        "qa tester games",
        "game testing",
        "testes de jogos",
    ),
    "art": ("game art", "arte de jogos", "game artist", "artista de jogos"),
}


@lru_cache(maxsize=512)
def intent(term):
    from .matching import fold

    query = fold(term)
    for code, options in EXPLICIT.items():
        if query in options:
            return code
    for name, pattern in ENGINES.items():
        stripped = re.sub(pattern, " ", query)
        if stripped == query:
            continue
        if not stripped.strip():
            return name
        if (
            re.search(DEV, stripped)
            and not re.sub(
                r"\b(?:de|em|com|for|in|software|games?|jogos?|do|da)\b|" + DEV,
                "",
                stripped,
            ).strip()
        ):
            return name + " dev"
    return ""


def game_search(roles):
    return any(
        intent(t)
        or re.search(
            r"\b(?:unity3d|unity|godot|gdscript|ue[45]|unreal|gameplay|games?|gaming|gamedev|jogos?|level designer|designer de fases)\b",
            t,
            re.I,
        )
        for t in roles
    )


def classify(job, title, roles):
    from .matching import fold

    requests = [intent(t) for t in roles if intent(t)]
    if not requests or re.search(EXCLUDE, title):
        return None
    studio = job["source"] in GAME_BOARDS
    topic = job.get("topic", "")
    text = re.sub(
        r"\b(?:sense of|promote|team|foster|culture of|our values are|spirit of) unity\b",
        "",
        fold(job["text"]),
    )
    engines = {
        name: (
            "title"
            if re.search(rx, title)
            else "description"
            if re.search(rx, text)
            else "feed"
            if topic == name.lower()
            else ""
        )
        for name, rx in ENGINES.items()
    }
    context = bool(
        studio
        or re.search(GAMING, title)
        or re.search(TECH, text)
        or any(engines.values())
    )
    if not context:
        return None
    qa = bool(
        re.search(QA, title)
        or re.search(r"\b(?:in test|test automation|lqa|fq[a])\b", title)
    )
    dev = bool(
        re.search(DEV, title)
        and not qa
        and not re.search(
            r"\b(?:product manager|director of engineering|manager|talent pool|internship program)\b",
            title,
        )
    )
    design = bool(re.search(DESIGN, title))
    art = bool(
        re.search(ART, title)
        or re.search(
            r"\b(?:game artist|artista de jogos|sound engineer|audio engineer|audio programmer|composer|compositor|technical sound designer|game animator|art director|animator|animador|artist[a]? de audio|game audio|[23]d modeler)\b",
            title,
        )
    )
    specialty = bool(
        re.search(
            r"\b(?:live ?ops|game producer|game production|game writer|audio programmer|game economist|game analyst|game localization|game localisation|game translator)\b",
            title,
        )
    )
    for req in requests:
        if req in ENGINES or req.endswith(" dev"):
            name = req.split()[0]
            if req.endswith(" dev") and not dev:
                continue
            if engines[name] and (
                dev
                or design
                or art
                or qa
                or specialty
                or re.search(ENGINES[name], title)
            ):
                return (name, engines[name])
        elif (
            (req == "dev" and dev)
            or (req == "qa" and qa)
            or (req == "art" and art)
            or (req == "design" and design)
            or (req == "all" and (dev or qa or art or design or specialty))
        ):
            if re.search(GAMING, title) or re.search(TECH, title):
                return ("Games", "title")
            for name, reason in engines.items():
                if reason in {"title", "description"}:
                    return (name, reason)
            if re.search(TECH, text):
                return ("Games", "description")
            return ("Games", "studio" if studio else "description")
    return None
