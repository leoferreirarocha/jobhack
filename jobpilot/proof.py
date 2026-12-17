"""Signals shared by the resume selector and the editor diagnostics."""

import re

SPECIFIC = re.compile(r"\b\d+(?:[.,]\d+)?(?:%|\s+(?!a\b|to\b)\w+)|\d+x\b")
ACTION = re.compile(
    r"^(- )?(reviewed|conduzi|realizei|registrei|organizei|controlei|revisei|acompanhei|analisei|redigi|monitorei|executei|produzi|reported|prepared|conducted|ran|tested|managed|maintained|wrote|tracked|performed|cleaned|modeled|assisted|built|led|taught|implemented|created|reduced|developed|designed|managed|automated|coordinated|delivered|improved|trained|wrote|criei|desenvolvi|implementei|reduzi|liderei|automatizei|coordenei|ministrei|elaborei|planejei|atendi|gerenciei|aumentei|melhorei)\b"
)
