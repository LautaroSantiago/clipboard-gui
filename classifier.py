"""
classifier.py
Clasifica texto copiado al portapapeles en dos categorías:
  - "codigo"    -> con un `language` asociado (python, shell, java, javascript,
                   html, sql, json, css, c, cpp, typescript, o el nombre que
                   reconozca pygments para cualquier otro lenguaje)
  - "enunciado" -> texto plano / prosa (sin `language`)

Sin dependencia de GTK: se puede importar y testear de forma aislada
(ver test_classifier.py).

Nota de diseño: pygments incluye analyse_text() por lexer, pero en la
práctica da puntajes muy bajos/poco confiables para snippets cortos y
limpios (probado empíricamente). Por eso la detección de lenguaje se hace
con patrones propios, curados y pesados a mano; pygments sólo se usa como
fallback abierto -detrás de un filtro estructural- para reconocer lenguajes
no contemplados en la lista curada ("cualquier otro lenguaje que se use
más", como pidió el usuario).
"""
from __future__ import annotations

import re
from pygments.lexers import guess_lexer
from pygments.util import ClassNotFound

# ---------------------------------------------------------------------------
# 1) Heurística de shell / comandos de Linux (se resuelve antes que el resto:
#    un comando suelto de una línea es demasiado corto para puntuar bien con
#    cualquier scoring por keywords "de a varias por línea").
# ---------------------------------------------------------------------------
_SAFE_COMMANDS = {
    'sudo', 'apt', 'apt-get', 'dpkg', 'snap', 'systemctl', 'journalctl',
    'chmod', 'chown', 'chgrp', 'mkdir', 'rmdir', 'grep', 'egrep', 'awk',
    'sed', 'curl', 'wget', 'ssh', 'scp', 'rsync', 'git', 'docker',
    'docker-compose', 'npm', 'npx', 'pip', 'pip3', 'python3', 'crontab',
    'ifconfig', 'lsblk', 'lsusb', 'lspci', 'dmesg', 'htop', 'uname',
    'whoami', 'pwd', 'uptime', 'netstat', 'nmcli', 'iwconfig', 'xrandr',
    'xdotool', 'wmctrl', 'ufw', 'iptables', 'fdisk', 'mount', 'umount',
    'useradd', 'usermod', 'userdel', 'passwd', 'chattr', 'lsattr',
    'xclip', 'xsel', 'service', 'nano', 'vim',
}
_AMBIGUOUS_COMMANDS = {
    'cd', 'ls', 'cp', 'mv', 'rm', 'find', 'man', 'cat', 'less', 'more',
    'tee', 'id', 'su', 'who', 'kill', 'top', 'ps', 'file', 'tar', 'diff',
    'stat', 'node', 'make', 'echo', 'export', 'source', 'history', 'head',
    'tail', 'which', 'ping', 'ip', 'test',
}
_STRONG_SIGNAL = re.compile(
    r'(?:^|\s)(--?[A-Za-z][\w-]*|~?/[\w./*-]+|\$\([^)]+\)|&&|\|\||\||>>?|<|\$\w)'
)


def _first_token(line: str) -> str:
    stripped = line.strip().lstrip('$#').strip()
    tokens = stripped.split()
    if tokens and tokens[0] == 'sudo' and len(tokens) > 1:
        return tokens[1]
    return tokens[0] if tokens else ''


def _looks_like_shell(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return False
    first_line = stripped.splitlines()[0]
    if first_line.startswith('#!') and 'sh' in first_line:
        return True
    lines = [l for l in stripped.splitlines() if l.strip()][:10]
    if not lines:
        return False
    hits = 0
    for line in lines:
        word = _first_token(line)
        if word in _SAFE_COMMANDS:
            hits += 1
        elif word in _AMBIGUOUS_COMMANDS and _STRONG_SIGNAL.search(line):
            hits += 1
    return hits >= max(1, round(len(lines) * 0.5))


# ---------------------------------------------------------------------------
# 2) Patrones curados por lenguaje. Cada tupla es (regex, peso). El score de
#    un lenguaje es la suma de (cantidad de matches * peso).
# ---------------------------------------------------------------------------
_LANG_PATTERNS: dict[str, list[tuple[str, float]]] = {
    'python': [
        (r'\bdef\s+\w+\s*\(', 3), (r'\bself\b', 1.5), (r'\bimport\s+\w+', 1.5),
        (r'\bfrom\s+\w+\s+import\b', 3), (r'\belif\b', 3), (r'\blambda\b', 2),
        (r'^\s*#.*', 0.5), (r'\bprint\(', 4), (r'\b__init__\b', 3),
        (r'\bexcept\b', 2), (r'\byield\b', 2), (r'\bNone\b', 1),
        (r'\bTrue\b|\bFalse\b', 1), (r':\s*\n', 1), (r'\bclass\s+\w+.*:', 2.5),
        (r'^>>>\s', 4), (r'\bawait\s+\w|\basync\s+def', 3),
    ],
    'java': [
        (r'\bpublic\s+class\b', 4), (r'\bpublic\s+static\s+void\s+main\b', 5),
        (r'\bSystem\.out\.print', 4), (r'\bprivate\s+\w+\s+\w+', 1.5),
        (r'\bnew\s+\w+\(', 1.5), (r'\bimport\s+java\.', 3), (r'\bextends\b', 2),
        (r'\bimplements\b', 2), (r'@Override', 3), (r';\s*$', 0.3),
        (r'\bString\[\]', 3), (r'\bpublic\s+\w+\s+\w+\s*\(', 1.5),
    ],
    'javascript': [
        (r'\bfunction\s*\w*\s*\(', 2.5), (r'\bconst\s+\w+\s*=', 1.5),
        (r'\blet\s+\w+\s*=', 1.5), (r'=>', 2.5), (r'\bconsole\.log\(', 4),
        (r'\bdocument\.', 3), (r'\brequire\(', 3), (r'\bmodule\.exports\b', 4),
        (r'\bexport\s+default\b', 3), (r'`[^`]*\$\{[^}]*\}', 3),
        (r'\bvar\s+\w+\s*=', 1.2),
    ],
    'html': [
        (r'<!DOCTYPE', 5), (r'</?html', 4), (r'</?div', 1.5), (r'</?span', 1.5),
        (r'</?body', 3), (r'</?head', 3), (r'</?script', 3), (r'</?style', 2),
    ],
    'sql': [
        (r'\bSELECT\b[\s\S]*\bFROM\b', 5), (r'\bINSERT\s+INTO\b', 5),
        (r'\bUPDATE\b[\s\S]*\bSET\b', 5), (r'\bDELETE\s+FROM\b', 5),
        (r'\bCREATE\s+TABLE\b', 5), (r'\bWHERE\b', 1), (r'\bJOIN\b', 2),
        (r'\bGROUP\s+BY\b', 2), (r'\bORDER\s+BY\b', 1.5),
    ],
    'json': [
        (r'^\s*[\{\[]', 1), (r'"[\w-]+"\s*:', 2), (r':\s*"[^"]*"', 1),
        (r':\s*(\d+|true|false|null)\b', 1), (r':\s*[\{\[]', 1),
    ],
    'css': [
        (r'[.#][\w-]+\s*\{', 3), (r'[\w-]+\s*:\s*[^;{}]+;', 1.2),
        (r'@media\b', 3), (r'\bpx\b|\brem\b|\bem\b', 0.5),
    ],
    'c': [
        (r'#include\s*<\w+\.h>', 4), (r'\bint\s+main\s*\(', 4), (r'\bprintf\(', 3),
        (r'\bscanf\(', 3), (r'\bstruct\s+\w+', 2), (r'\bmalloc\(', 3),
    ],
    'cpp': [
        (r'#include\s*<\w+>', 2.5), (r'\bstd::', 4), (r'\bcout\s*<<', 4),
        (r'\bcin\s*>>', 4), (r'\busing\s+namespace\s+std', 4),
        (r'\bpublic:|\bprivate:|\bprotected:', 2),
    ],
    'typescript': [
        (r':\s*(string|number|boolean|any|void)\b', 3), (r'\binterface\s+\w+', 4),
        (r'\btype\s+\w+\s*=', 3),
    ],
}

_DISPLAY_NAMES = {
    'python': 'Python', 'shell': 'Shell', 'java': 'Java',
    'javascript': 'JavaScript', 'html': 'HTML', 'typescript': 'TypeScript',
    'c': 'C', 'cpp': 'C++', 'sql': 'SQL', 'css': 'CSS', 'json': 'JSON',
    'otro': 'Otro',
}

_UNHELPFUL_GUESSES = {
    'text', 'text only', 'default', 'other', 'fallback', 'todotxt',
    'unixconfig', 'ini', 'properties', 'rst', 'restructuredtext',
}

MIN_LANG_SCORE = 3.0

# Filtro estructural genérico para habilitar el fallback abierto de
# pygments (evita que prosa suelta -que puede tener paréntesis sueltos por
# notación de complejidad "O(n)", citas, etc.- termine etiquetada con algún
# lenguaje raro sólo porque pygments "elige el menos malo"). Las llaves
# {} prácticamente no aparecen en prosa en español/inglés, así que son la
# señal fuerte; el resto suma pero no alcanza por sí solo.
_BRACES = re.compile(r'[{}]')
_WEAK_STRUCT = re.compile(r';|</?[a-zA-Z][\w-]*>|=>|==|!=|&&|\|\||::|->')


def _looks_structurally_like_code(text: str) -> bool:
    braces = len(_BRACES.findall(text))
    weak = len(_WEAK_STRUCT.findall(text))
    return braces >= 2 or (braces >= 1 and weak >= 4) or weak >= 6


def _best_curated_language(text: str) -> tuple[str | None, float, int, float]:
    """Devuelve (lenguaje, score, coincidencias_totales, peso_max).
    total_matches y peso_max sirven para exigir corroboración: una sola
    mención suelta de una palabra clave (ej. "<script>" citado en una
    consigna) no alcanza si no se repite o viene acompañada de otra señal,
    salvo que sea MUY distintiva por sí sola (peso_max >= 4)."""
    best_lang, best_score, best_total, best_max = None, 0.0, 0, 0.0
    for lang, patterns in _LANG_PATTERNS.items():
        score, total_matches, max_weight = 0.0, 0, 0.0
        for pattern, weight in patterns:
            matches = re.findall(pattern, text, re.MULTILINE)
            if matches:
                total_matches += len(matches)
                score += len(matches) * weight
                max_weight = max(max_weight, weight)
        if score > best_score:
            best_lang, best_score, best_total, best_max = lang, score, total_matches, max_weight
    return best_lang, best_score, best_total, best_max


def classify_text(text: str) -> tuple[str, str | None]:
    """Devuelve (categoria, lenguaje). categoria es 'codigo' o 'enunciado'."""
    if not text or not text.strip():
        return ('enunciado', None)

    if _looks_like_shell(text):
        return ('codigo', 'shell')

    lang, score, total_matches, max_weight = _best_curated_language(text)
    if lang and score >= MIN_LANG_SCORE and (total_matches >= 2 or max_weight >= 4):
        return ('codigo', lang)

    # Fallback abierto: sólo si el texto ya "parece código" estructuralmente,
    # se le pregunta a pygments qué lenguaje le parece que es (esto cubre
    # "cualquier otro lenguaje que se use más" sin arriesgar falsos
    # positivos sobre prosa común). Si pygments devuelve un nombre poco
    # útil (lexer combinado, genérico), se guarda como "otro" en vez de
    # mostrar una etiqueta rara o engañosa.
    if _looks_structurally_like_code(text):
        try:
            guessed = guess_lexer(text)
            raw_name = guessed.aliases[0] if getattr(guessed, 'aliases', None) else guessed.name
            name = raw_name.lower().strip()
            if not name or '+' in name or name in _UNHELPFUL_GUESSES:
                name = 'otro'
            return ('codigo', name)
        except ClassNotFound:
            return ('codigo', 'otro')

    return ('enunciado', None)


def display_language(language: str | None) -> str:
    """Nombre para mostrar en la UI (capitalizado, casos especiales)."""
    if not language:
        return ''
    return _DISPLAY_NAMES.get(language, language.capitalize())
