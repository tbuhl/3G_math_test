from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Sequence, Tuple

Task = Dict[str, Any]


def _fmt(value: float, digits: int = 3) -> str:
    if abs(value - round(value)) < 1e-10:
        return str(int(round(value)))
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


def _fmt_dk(value: float, digits: int = 3) -> str:
    return _fmt(value, digits).replace(".", ",")


def _tex_num(value: float, digits: int = 3) -> str:
    return _fmt(value, digits).replace(".", "{,}")


def _power_tex(base: str, exponent: int) -> str:
    if exponent == 0:
        return "1"
    if exponent == 1:
        return base
    return f"{base}^{exponent}"


def _coef_var_tex(coef: float, var: str) -> str:
    if abs(coef) < 1e-12:
        return ""
    if abs(coef - 1) < 1e-12:
        return var
    if abs(coef + 1) < 1e-12:
        return f"-{var}"
    return f"{_tex_num(coef)}{var}"


def _coef_factor_tex(coef: float, factor: str) -> str:
    if abs(coef) < 1e-12:
        return ""
    if not factor:
        return _tex_num(coef)
    if factor == "1":
        return _tex_num(coef)
    if abs(coef - 1) < 1e-12:
        return factor
    if abs(coef + 1) < 1e-12:
        return f"-{factor}"
    dot = r"\cdot " if factor.startswith("\\") else ""
    return f"{_tex_num(coef)}{dot}{factor}"


def _join_terms_tex(*terms: str) -> str:
    cleaned = [term for term in terms if term]
    if not cleaned:
        return "0"

    output: List[str] = []
    for term in cleaned:
        negative = term.startswith("-")
        body = term[1:] if negative else term
        if not output:
            output.append(f"-{body}" if negative else body)
        else:
            output.append((" - " if negative else " + ") + body)
    return "".join(output)


def _linear_tex(a: float, b: float, var: str = "x") -> str:
    return _join_terms_tex(_coef_var_tex(a, var), _tex_num(b) if b else "")


def _quadratic_tex(a: float, b: float, c: float, var: str = "x") -> str:
    return _join_terms_tex(
        _coef_factor_tex(a, f"{var}^2"),
        _coef_var_tex(b, var),
        _tex_num(c) if c else "",
    )


def _exp_arg_tex(k: int, var: str = "x") -> str:
    return _coef_var_tex(k, var)


def _exp_plain(k: int) -> str:
    return "e^x" if k == 1 else f"e^({k}x)"


def _coef_exp_plain(k: int) -> str:
    return _exp_plain(k) if k == 1 else f"{k}{_exp_plain(k)}"


def _choice_payload(options: Sequence[str], correct_index: int) -> Dict[str, Any]:
    labels = ["A", "B", "C", "D"]
    return {
        "type": "choice",
        "options": [{"id": labels[i], "text": options[i]} for i in range(len(options))],
        "correct": labels[correct_index],
    }


def _normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _n_choose_r(n: int, r: int) -> int:
    return math.factorial(n) // (math.factorial(r) * math.factorial(n - r))


def _shuffle_options(
    rng: random.Random, options: Sequence[str], correct_index: int
) -> Tuple[List[str], int]:
    pairs = list(enumerate(options))
    rng.shuffle(pairs)
    shuffled = [text for _, text in pairs]
    new_correct = next(i for i, (idx, _) in enumerate(pairs) if idx == correct_index)
    return shuffled, new_correct


def template_harmonic(rng: random.Random) -> Task:
    amp = rng.randint(2, 9)
    b = rng.choice([1, 2, 3, 4, 5])
    shift = rng.choice([i for i in range(-4, 5) if i != 0])
    period = 2 * math.pi / b
    inner = _join_terms_tex(_coef_var_tex(b, "x"), _tex_num(shift))

    return {
        "topic": "Trigonometriske funktioner",
        "subtype": "amplitude_og_periode",
        "difficulty": 2,
        "points": 10,
        "signature": ("harmonic", amp, b, shift),
        "prompt": (
            "En harmonisk svingning er givet ved\n\n"
            f"$$f(x)={amp}\\sin({inner}).$$\n\n"
            "Bestem amplituden $A$ og perioden $T$."
        ),
        "answer": {
            "type": "pair",
            "values": [float(amp), period],
            "labels": ["A", "T"],
            "tolerance": 0.01,
        },
        "hints": [
            "Amplituden er tallet foran sinus.",
            "Perioden findes som T = 2*pi/b.",
            "Faseforskydningen ændrer ikke perioden.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Hvad er koefficienten b foran x?",
                "answer": {"type": "number", "value": float(b), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Beregn perioden T = 2*pi/b.",
                "answer": {"type": "number", "value": period, "tolerance": 0.01},
            },
        ],
        "solution": [
            f"Amplituden er A = {amp}.",
            f"Her er b = {b}, så T = 2*pi/{b} = {_fmt(period)}.",
        ],
    }


def template_integral_area(rng: random.Random) -> Task:
    a = rng.randint(1, 9)
    scale = rng.randint(1, 4)
    upper = rng.randint(2, 7)

    area = 2 * scale * (math.sqrt(upper**2 + a) - math.sqrt(a))
    ub = upper**2 + a
    factor = "" if scale == 1 else f"{scale}\\cdot "

    return {
        "topic": "Integralregning",
        "subtype": "substitution_og_areal",
        "difficulty": 3,
        "points": 10,
        "signature": ("integral", a, scale, upper),
        "prompt": (
            "En funktion er givet ved\n\n"
            f"$$f(x)={factor}\\frac{{2x}}{{\\sqrt{{x^2+{a}}}}}.$$\n\n"
            f"Bestem arealet under grafen fra $x=0$ til $x={upper}$."
        ),
        "answer": {"type": "number", "value": area, "tolerance": 0.02},
        "hints": [
            "Brug substitutionen u = x^2 + a.",
            "Du har du = 2x dx.",
            "Arealet findes som F(upper) - F(0).",
        ],
        "step_checks": [
            {
                "prompt": f"Mellemregning 1: Beregn u({upper}) = {upper}^2 + {a}.",
                "answer": {"type": "number", "value": float(ub), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Beregn F(0).",
                "answer": {
                    "type": "number",
                    "value": 2 * scale * math.sqrt(a),
                    "tolerance": 0.02,
                },
            },
        ],
        "solution": [
            f"Med u = x^2 + {a} fås du = 2x dx.",
            f"En stamfunktion er F(x) = {2 * scale}*sqrt(x^2 + {a}).",
            (
                f"A = F({upper}) - F(0) = {2 * scale}*(sqrt({ub}) - sqrt({a}))"
                f" = {_fmt(area)}."
            ),
        ],
    }


def template_zero_product(rng: random.Random) -> Task:
    power = rng.randint(2, 5)
    p = rng.choice([-8, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 8])
    root = rng.choice([i for i in range(-6, 7) if i != 0])
    q = -p * root
    factor = _linear_tex(p, q)

    return {
        "topic": "Ligninger",
        "subtype": "nulprodukt",
        "difficulty": 2,
        "points": 10,
        "signature": ("zero_product", power, p, root),
        "prompt": (
            "Løs ligningen\n\n"
            f"$$x^{power}({factor})=0.$$\n\n"
            "Angiv løsningerne som en mængde, fx `0, 2`."
        ),
        "answer": {
            "type": "set",
            "values": sorted({0.0, float(root)}),
            "tolerance": 0.01,
        },
        "hints": [
            "Brug nulreglen: et produkt er 0, hvis mindst en faktor er 0.",
            f"Første faktor giver x = 0 med multiplicitet {power}.",
            f"Anden faktor giver {factor} = 0.",
        ],
        "step_checks": [
            {
                "prompt": f"Mellemregning 1: Løs {factor} = 0.",
                "answer": {"type": "number", "value": float(root), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Angiv roden fra x^n = 0.",
                "answer": {"type": "number", "value": 0.0, "tolerance": 0.0},
            },
        ],
        "solution": [
            f"x^{power} = 0 giver x = 0.",
            f"{factor} = 0 giver x = {_fmt(root)}.",
            f"Løsningsmængden er {{{', '.join(_fmt(v) for v in sorted({0.0, float(root)}))}}}.",
        ],
    }


def template_tangent(rng: random.Random) -> Task:
    a = rng.choice([i for i in range(-4, 5) if i != 0])
    b = rng.randint(1, 4)
    c = rng.randint(-6, 8)
    slope = a + b
    linear = _coef_var_tex(a, "x")
    sine = rf"\sin({_coef_var_tex(b, 'x')})"
    expression = _join_terms_tex(linear, sine, _tex_num(c) if c else "")

    return {
        "topic": "Differentialregning",
        "subtype": "tangent_i_punkt",
        "difficulty": 2,
        "points": 10,
        "signature": ("tangent", a, b, c),
        "prompt": (
            "En funktion er givet ved\n\n"
            f"$$f(x)={expression}.$$\n\n"
            "Bestem ligningen for tangenten i punktet med $x=0$. "
            "Angiv svaret som `m,b`, hvor tangenten har formen $y=mx+b$."
        ),
        "answer": {
            "type": "pair",
            "values": [float(slope), float(c)],
            "labels": ["m", "b"],
            "tolerance": 0.01,
        },
        "hints": [
            "Find f'(x), og beregn f'(0) for at få hældningen.",
            "sin(0) = 0 og cos(0) = 1.",
            "Punktet på grafen er (0, f(0)).",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn f'(0).",
                "answer": {"type": "number", "value": float(slope), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Beregn f(0).",
                "answer": {"type": "number", "value": float(c), "tolerance": 0.01},
            },
        ],
        "solution": [
            f"f'(x) = {_join_terms_tex(_tex_num(a), _coef_factor_tex(b, rf'\\cos({_exp_arg_tex(b)})'))}.",
            f"f'(0) = {a} + {b} = {slope}.",
            f"f(0) = {c}, så tangenten er y = {_linear_tex(slope, c)}.",
        ],
    }


def template_log_tangent(rng: random.Random) -> Task:
    a = rng.randint(1, 5)
    b = rng.choice([i for i in range(-5, 6) if i != 0])
    c = rng.randint(-6, 8)
    slope = a + b
    intercept = c - a
    expression = _join_terms_tex(
        _coef_factor_tex(a, r"\ln(x)"), _coef_var_tex(b, "x"), _tex_num(c) if c else ""
    )

    return {
        "topic": "Differentialregning",
        "subtype": "tangent_med_ln",
        "difficulty": 3,
        "points": 10,
        "signature": ("log_tangent", a, b, c),
        "prompt": (
            "En funktion er bestemt ved\n\n"
            f"$$f(x)={expression},\\quad x>0.$$\n\n"
            "Bestem en ligning for tangenten til grafen i punktet $P(1,f(1))$. "
            "Angiv svaret som `m,b`, hvor tangenten har formen $y=mx+b$."
        ),
        "answer": {
            "type": "pair",
            "values": [float(slope), float(intercept)],
            "labels": ["m", "b"],
            "tolerance": 0.01,
        },
        "hints": [
            "Brug at (ln(x))' = 1/x.",
            "Hældningen er f'(1).",
            "Når du kender punkt og hældning, kan du finde b i y = mx + b.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn f'(1).",
                "answer": {"type": "number", "value": float(slope), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Beregn f(1).",
                "answer": {"type": "number", "value": float(b + c), "tolerance": 0.01},
            },
        ],
        "solution": [
            f"f'(x) = {_join_terms_tex(f'{a}/x', _tex_num(b) if b else '')}, så f'(1) = {slope}.",
            f"f(1) = {b + c}, fordi ln(1) = 0.",
            f"Tangenten er y = {_linear_tex(slope, intercept)}.",
        ],
    }


def template_diff_eq_choice(rng: random.Random) -> Task:
    cooling = rng.choice([True, False])

    if cooling:
        env_temp = rng.randint(18, 26)
        k = rng.choice([0.01, 0.015, 0.02, 0.03, 0.04, 0.05])
        k_txt = _fmt_dk(k, 3)
        correct = f"f'(t) = {k_txt}({env_temp} - f(t))"
        distractors = [
            f"f'(t) = {k_txt}(f(t) - {env_temp})",
            f"f'(t) = -{k_txt}f(t)",
            f"f'(t) = {env_temp} - {k_txt}t",
        ]
        prompt = (
            "I en model for afkøling er væksthastigheden proportional med forskellen "
            "mellem omgivelsernes temperatur og vandbadets temperatur.\n\n"
            f"Omgivelsernes temperatur er ${env_temp}\\, ^\\circ\\mathrm{{C}}$, "
            f"og proportionalitetskonstanten er ${k_txt}$.\n\n"
            "Hvilken differentialligning passer bedst?"
        )
        steps = [
            {
                "prompt": "Mellemregning 1: Hvad er ligevægtstemperaturen?",
                "answer": {
                    "type": "number",
                    "value": float(env_temp),
                    "tolerance": 0.0,
                },
            },
            {
                "prompt": "Mellemregning 2: Skal f(t) bevæge sig mod eller væk fra ligevægten?",
                "answer": {"type": "text", "value": "mod"},
            },
        ]
        hints = [
            "Ved afkøling bevæger temperaturen sig mod omgivelsernes temperatur.",
            "Udtrykket i parentes skal blive 0 i ligevægt.",
            "Brug Newtons afkølingslov: f'(t) = k*(T_omg - f(t)).",
        ]
        solution = [
            "Differensen til ligevægt er T_omg - f(t).",
            f"Her er T_omg = {env_temp} og k = {k_txt}.",
            f"Derfor er differentialligningen {correct}.",
        ]
        signature = ("diff_eq_choice_cooling", env_temp, k)
    else:
        k = rng.choice([-0.4, -0.3, -0.2, 0.2, 0.3, 0.4])
        k_txt = _fmt_dk(k, 3)
        correct = f"y' = {k_txt}y"
        distractors = [
            f"y' = y {('- ' + _fmt_dk(abs(k), 3)) if k < 0 else ('+ ' + k_txt)}",
            f"y' = {_fmt_dk(-k, 3)}y",
            f"y' = {k_txt}x",
        ]
        prompt = (
            "En størrelse $y$ har en væksthastighed, der er proportional med den aktuelle værdi $y$.\n\n"
            f"Proportionalitetskonstanten er ${k_txt}$.\n\n"
            "Hvilken differentialligning passer bedst?"
        )
        steps = [
            {
                "prompt": "Mellemregning 1: Hvilken variabel skal stå på højre side pga. proportionalitet? (x eller y)",
                "answer": {"type": "text", "value": "y"},
            },
            {
                "prompt": "Mellemregning 2: Indsæt konstanten k. Skriv k-værdien.",
                "answer": {"type": "number", "value": float(k), "tolerance": 0.001},
            },
        ]
        hints = [
            "Proportional med y betyder y' = k*y.",
            "Konstanten k bestemmer vækst eller aftagning via fortegn.",
            "Hvis k er negativ, er det et henfald.",
        ]
        solution = [
            "Proportionalitet med den aktuelle størrelse giver y' = k*y.",
            f"Her er k = {k_txt}, så {correct}.",
        ]
        signature = ("diff_eq_choice_growth", k)

    options = [correct] + distractors
    shuffled, correct_idx = _shuffle_options(rng, options, 0)

    return {
        "topic": "Differentialligninger",
        "subtype": "modelvalg",
        "difficulty": 3,
        "points": 10,
        "signature": signature + tuple(shuffled),
        "prompt": prompt,
        "answer": _choice_payload(shuffled, correct_idx),
        "hints": hints,
        "step_checks": steps,
        "solution": solution,
    }


def template_diff_eq_solution_check(rng: random.Random) -> Task:
    a = rng.choice([1, 2, 3, 4])
    m = rng.randint(1, 5)
    variant = rng.choice(["true", "wrong_linear_sign", "wrong_square_sign", "missing_linear"])
    square_term = _coef_factor_tex(m, "x^2")
    linear_term = _coef_var_tex(2 * m, "x")
    base_minus = f"y - {square_term}"
    base_plus = f"y + {square_term}"
    scaled_minus = f"({base_minus})" if a == 1 else f"{a}({base_minus})"
    scaled_plus = f"({base_plus})" if a == 1 else f"{a}({base_plus})"
    true_rhs = f"{scaled_minus} + {linear_term}"
    if variant == "true":
        rhs = true_rhs
        correct = "Ja"
    elif variant == "wrong_linear_sign":
        rhs = f"{scaled_minus} - {linear_term}"
        correct = "Nej"
    elif variant == "wrong_square_sign":
        rhs = f"{scaled_plus} + {linear_term}"
        correct = "Nej"
    else:
        rhs = scaled_minus
        correct = "Nej"

    options = ["Ja", "Nej"]
    correct_idx = 0 if correct == "Ja" else 1

    return {
        "topic": "Differentialligninger",
        "subtype": "kontroller_løsning",
        "difficulty": 3,
        "points": 10,
        "signature": ("diff_eq_solution_check", a, m, variant),
        "prompt": (
            "En funktion er givet ved\n\n"
            f"$$f(x)=\\mathrm{{e}}^{{{_exp_arg_tex(a)}}}+{square_term}.$$\n\n"
            "Undersøg, om $f$ er en løsning til differentialligningen\n\n"
            f"$$y'={rhs}.$$"
        ),
        "answer": _choice_payload(options, correct_idx),
        "hints": [
            "Differentier f(x).",
            "Indsæt y = f(x) på højre side af differentialligningen.",
            "Sammenlign de to udtryk led for led.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Hvad er koefficienten foran e-leddet i f'(x)?",
                "answer": {"type": "number", "value": float(a), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Hvad er koefficienten foran x i f'(x)?",
                "answer": {"type": "number", "value": float(2 * m), "tolerance": 0.0},
            },
        ],
        "solution": [
            f"f'(x) = {_coef_exp_plain(a)} + {linear_term}.",
            f"Den rigtige højreside efter indsættelse skal være {true_rhs}.",
            f"Svaret er derfor: {correct}.",
        ],
    }


def template_algebra_value(rng: random.Random) -> Task:
    a = rng.choice([i for i in range(-9, 10) if i != 0])
    b = rng.randint(-9, 9)
    while a + b == 0:
        b = rng.randint(-9, 9)

    reduced_value = 3 * a * (a + b)

    return {
        "topic": "Algebra",
        "subtype": "reduktion",
        "difficulty": 2,
        "points": 10,
        "signature": ("algebra", a, b),
        "prompt": (
            "Reducer udtrykket\n\n"
            "$$\\frac{6a(a^2+b^2+2ab)}{2(a+b)}$$\n\n"
            f"og bestem derefter værdien for $a={a}$ og $b={b}$."
        ),
        "answer": {"type": "number", "value": float(reduced_value), "tolerance": 0.01},
        "hints": [
            "a^2 + b^2 + 2ab kan skrives som (a+b)^2.",
            "Forkort en faktor (a+b) i tæller og nævner.",
            "Det reducerede udtryk bliver 3a(a+b).",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn a+b.",
                "answer": {"type": "number", "value": float(a + b), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Beregn 3a.",
                "answer": {"type": "number", "value": float(3 * a), "tolerance": 0.0},
            },
        ],
        "solution": [
            "a^2 + b^2 + 2ab = (a+b)^2.",
            "Udtrykket reduceres til 3a(a+b).",
            f"Indsat: 3*({a})*({a+b}) = {reduced_value}.",
        ],
    }


def template_fraction_reduction(rng: random.Random) -> Task:
    k = rng.choice([2, 3, 4, 5, 6, 7, 8])
    a = rng.choice([2, 3, 4, 5, 6])
    x_val = rng.randint(-3, 4)
    y_val = rng.randint(-3, 4)
    while x_val == y_val:
        y_val = rng.randint(-3, 4)
    numerator_factor = k * a
    denominator_factor = a
    value = k / (x_val - y_val)

    return {
        "topic": "Algebra",
        "subtype": "forkort_broek",
        "difficulty": 2,
        "points": 10,
        "signature": ("fraction_reduction", k, a, x_val, y_val),
        "prompt": (
            f"Reducer udtrykket, og bestem værdien for $x={x_val}$ og $y={y_val}$:\n\n"
            f"$$\\frac{{{numerator_factor}(x-y)}}{{{denominator_factor}(x^2+y^2-2xy)}}.$$"
        ),
        "answer": {"type": "number", "value": float(value), "tolerance": 0.01},
        "hints": [
            "Brug at x^2 + y^2 - 2xy = (x-y)^2.",
            "Forkort en faktor (x-y).",
            "Indsæt de oplyste værdier for x og y til sidst.",
        ],
        "step_checks": [
            {
                "prompt": f"Mellemregning 1: Hvad er x-y for x={x_val} og y={y_val}?",
                "answer": {"type": "number", "value": float(x_val - y_val), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Hvad er koefficienten efter forkortning?",
                "answer": {"type": "number", "value": float(k), "tolerance": 0.0},
            },
        ],
        "solution": [
            "Nævneren indeholder (x-y)^2.",
            f"Udtrykket reduceres til {k}/(x-y).",
            f"For x={x_val} og y={y_val} fås {k}/({x_val-y_val}) = {_fmt(value)}.",
        ],
    }


def template_monotonicity(rng: random.Random) -> Task:
    p = rng.choice([i for i in range(-8, 9) if i != 0])
    q = rng.randint(-6, 6)
    c = rng.randint(1, 5)
    split = -p / 2
    split_txt = _fmt(split)
    exponent = _quadratic_tex(1, p, q)

    correct = f"Aftagende på (-inf, {split_txt}) og voksende på ({split_txt}, inf)"
    option2 = f"Voksende på (-inf, {split_txt}) og aftagende på ({split_txt}, inf)"
    option3 = "Voksende på hele R"
    option4 = "Aftagende på hele R"

    shuffled, correct_idx = _shuffle_options(rng, [correct, option2, option3, option4], 0)

    return {
        "topic": "Monotoniforhold",
        "subtype": "eksponential_funktion",
        "difficulty": 3,
        "points": 10,
        "signature": ("mono", p, q, c),
        "prompt": (
            "En funktion er givet ved\n\n"
            f"$$f(x)={c}\\mathrm{{e}}^{{{exponent}}}.$$\n\n"
            "Vælg den korrekte beskrivelse af monotoniforholdene."
        ),
        "answer": _choice_payload(shuffled, correct_idx),
        "hints": [
            "Eksponentialleddet er altid positivt.",
            "Fortegnet af f'(x) styres af faktoren 2x+p.",
            "Skiftet sker ved 2x+p = 0.",
        ],
        "step_checks": [
            {
                "prompt": f"Mellemregning 1: Løs 2x {('+' if p > 0 else '-')} {abs(p)} = 0.",
                "answer": {"type": "number", "value": split, "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Hvad er fortegnet af 2x+p for x langt større end skiftpunktet? Svar med + eller -.",
                "answer": {"type": "text", "value": "+"},
            },
        ],
        "solution": [
            f"f'(x) = {c}*e^({exponent})*(2x {('+' if p > 0 else '-')} {abs(p)}).",
            "Eksponentialleddet er positivt, så fortegnet bestemmes af parentesen.",
            f"Skiftpunktet er x = {split_txt}.",
            "Dermed er funktionen aftagende før skiftpunktet og voksende efter.",
        ],
    }


def template_normal_prob(rng: random.Random) -> Task:
    mu = rng.randint(130, 220)
    sigma = rng.randint(8, 24)

    z1 = rng.choice([-1.9, -1.6, -1.3, -1.1, -0.9, -0.7])
    z2 = rng.choice([0.5, 0.7, 0.9, 1.1, 1.3, 1.6, 1.9])
    low = mu + z1 * sigma
    high = mu + z2 * sigma

    probability = _normal_cdf(z2) - _normal_cdf(z1)
    percent = 100 * probability

    return {
        "topic": "Sandsynlighed og statistik",
        "subtype": "normalfordeling_interval",
        "difficulty": 3,
        "points": 10,
        "signature": ("normal", mu, sigma, z1, z2),
        "prompt": (
            "En stokastisk variabel $X$ er normalfordelt med\n\n"
            f"$$\\mu={mu}\\quad \\text{{og}}\\quad \\sigma={sigma}.$$\n\n"
            f"Bestem $P({_fmt_dk(low, 1)}\\leq X\\leq {_fmt_dk(high, 1)})$.\n"
            "Svar i procent med mindst én decimal."
        ),
        "answer": {"type": "number", "value": percent, "tolerance": 0.25},
        "hints": [
            "Standardiser med z = (x-mu)/sigma.",
            "Brug P(a <= X <= b) = Phi(z2) - Phi(z1).",
            "Husk at gange med 100 for procent.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn z1 for nedre grænse.",
                "answer": {"type": "number", "value": z1, "tolerance": 0.05},
            },
            {
                "prompt": "Mellemregning 2: Beregn z2 for øvre grænse.",
                "answer": {"type": "number", "value": z2, "tolerance": 0.05},
            },
        ],
        "solution": [
            f"z1 = ({_fmt(low, 1)}-{mu})/{sigma} = {_fmt(z1)}.",
            f"z2 = ({_fmt(high, 1)}-{mu})/{sigma} = {_fmt(z2)}.",
            f"P = Phi(z2)-Phi(z1) = {_fmt(probability, 4)} = {_fmt(percent, 1)}%.",
        ],
    }


def template_normal_exceptional(rng: random.Random) -> Task:
    mu = rng.randint(130, 220)
    sigma = rng.randint(8, 24)
    z = rng.choice([-2.5, -2.2, -1.8, -1.5, 1.5, 1.8, 2.2, 2.5])
    value = mu + z * sigma
    exceptional = abs(z) > 2
    options = [
        "Ja, fordi værdien ligger mere end 2 spredninger fra middelværdien",
        "Nej, fordi værdien ligger højst 2 spredninger fra middelværdien",
        "Ja, fordi værdien er større end middelværdien",
        "Nej, fordi normalfordelingen ikke kan bruges til enkeltværdier",
    ]
    correct_idx = 0 if exceptional else 1

    return {
        "topic": "Sandsynlighed og statistik",
        "subtype": "normalfordeling_exceptionelt",
        "difficulty": 2,
        "points": 10,
        "signature": ("normal_exceptional", mu, sigma, z),
        "prompt": (
            "Batteritiden for en type bærbar computer kan beskrives ved en normalfordelt "
            "stokastisk variabel $X$ med\n\n"
            f"$$\\mu={mu}\\quad \\text{{og}}\\quad \\sigma={sigma}.$$\n\n"
            f"Afgør, om en batteritid på ${_fmt_dk(value, 1)}$ minutter er et exceptionelt udfald."
        ),
        "answer": _choice_payload(options, correct_idx),
        "hints": [
            "Beregn z = (x-mu)/sigma.",
            "Et udfald kaldes ofte exceptionelt, hvis |z| > 2.",
            "Sammenlign afstanden til middelværdien med 2 sigma.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn z-værdien.",
                "answer": {"type": "number", "value": z, "tolerance": 0.05},
            },
            {
                "prompt": "Mellemregning 2: Hvad er |z|?",
                "answer": {"type": "number", "value": abs(z), "tolerance": 0.05},
            },
        ],
        "solution": [
            f"z = ({_fmt(value, 1)} - {mu})/{sigma} = {_fmt(z)}.",
            f"|z| = {_fmt(abs(z))}.",
            "Udfaldet er exceptionelt." if exceptional else "Udfaldet er ikke exceptionelt.",
        ],
    }


def template_vector_axis(rng: random.Random) -> Task:
    roots = rng.sample([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5], 2)
    r1, r2 = roots[0], roots[1]
    while abs(r1) == abs(r2):
        roots = rng.sample([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5], 2)
        r1, r2 = roots[0], roots[1]

    a = rng.randint(-3, 8)
    x_values = sorted([r1 * r1 + a, r2 * r2 + a])

    b = -(r1 + r2)
    c = r1 * r2
    y_expr = _quadratic_tex(1, b, c, "t")
    x_expr = _quadratic_tex(1, 0, a, "t")

    return {
        "topic": "Vektorfunktioner",
        "subtype": "skæring_med_førsteakse",
        "difficulty": 3,
        "points": 10,
        "signature": ("vector_axis", r1, r2, a),
        "prompt": (
            "En vektorfunktion er givet ved\n\n"
            f"$$\\vec s(t)=\\begin{{pmatrix}}{x_expr}\\\\ {y_expr}\\end{{pmatrix}}.$$\n\n"
            "Bestem x-koordinaterne til banekurvens skæringspunkter med førsteaksen. "
            "Angiv svaret som en mængde, fx `1, 4`."
        ),
        "answer": {"type": "set", "values": x_values, "tolerance": 0.01},
        "hints": [
            "Skæring med førsteaksen betyder y(t) = 0.",
            "Løs andengradsligningen i t.",
            "Indsæt t-værdierne i x(t).",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Angiv den største t-værdi, der løser y(t)=0.",
                "answer": {
                    "type": "number",
                    "value": float(max(r1, r2)),
                    "tolerance": 0.01,
                },
            },
            {
                "prompt": "Mellemregning 2: Beregn x(t) for den mindste t-værdi.",
                "answer": {
                    "type": "number",
                    "value": float(min(r1, r2) ** 2 + a),
                    "tolerance": 0.01,
                },
            },
        ],
        "solution": [
            f"y(t) = {y_expr} = 0 giver t = {r1} og t = {r2}.",
            f"x({r1}) = {r1*r1+a}, og x({r2}) = {r2*r2+a}.",
            f"x-koordinaterne er {x_values[0]} og {x_values[1]}.",
        ],
    }


def template_vector_evaluate(rng: random.Random) -> Task:
    power = rng.randint(2, 5)
    a = rng.randint(-6, 6)
    b = rng.randint(-3, 7)
    x_value = 1 + a
    y_value = b
    x_expr = _join_terms_tex(_power_tex("t", power), _tex_num(a) if a else "")
    y_expr = _join_terms_tex(r"\ln(t)", _tex_num(b) if b else "")

    return {
        "topic": "Vektorfunktioner",
        "subtype": "punkt_på_banekurve",
        "difficulty": 2,
        "points": 10,
        "signature": ("vector_eval", power, a, b),
        "prompt": (
            "En vektorfunktion er givet ved\n\n"
            f"$$\\vec s(t)=\\begin{{pmatrix}}{x_expr}\\\\ {y_expr}\\end{{pmatrix}},\\quad t>0.$$\n\n"
            "Bestem $\\vec s(1)$. Angiv svaret som `x,y`."
        ),
        "answer": {
            "type": "pair",
            "values": [float(x_value), float(y_value)],
            "labels": ["x", "y"],
            "tolerance": 0.01,
        },
        "hints": [
            "Indsæt t = 1 i begge koordinatfunktioner.",
            "1 opløftet i en positiv potens er 1.",
            "ln(1) = 0.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn første koordinat.",
                "answer": {"type": "number", "value": float(x_value), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Beregn ln(1).",
                "answer": {"type": "number", "value": 0.0, "tolerance": 0.0},
            },
        ],
        "solution": [
            f"Første koordinat: 1^{power} + ({a}) = {x_value}.",
            f"Anden koordinat: ln(1) + ({b}) = {y_value}.",
            f"Derfor er s(1) = ({x_value}, {y_value}).",
        ],
    }


def template_vector_horizontal_tangent(rng: random.Random) -> Task:
    k = rng.randint(1, 5)
    a = rng.randint(-4, 6)
    b = rng.randint(-5, 5)
    y_expr = _join_terms_tex("t^3", _coef_var_tex(-3 * k * k, "t"), _tex_num(b) if b else "")
    x_expr = _quadratic_tex(1, 0, a, "t")

    return {
        "topic": "Vektorfunktioner",
        "subtype": "vandret_tangent",
        "difficulty": 3,
        "points": 10,
        "signature": ("vector_horizontal", k, a, b),
        "prompt": (
            "En vektorfunktion er givet ved\n\n"
            f"$$\\vec r(t)=\\begin{{pmatrix}}{x_expr}\\\\ {y_expr}\\end{{pmatrix}}.$$\n\n"
            "Bestem de t-værdier, hvor banekurven har vandret tangent."
        ),
        "answer": {"type": "set", "values": [-float(k), float(k)], "tolerance": 0.01},
        "hints": [
            "En vandret tangent kræver y'(t)=0.",
            "Differentier anden koordinatfunktion.",
            "Løs den andengradsligning, der kommer frem.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Hvad er konstanten k i løsningerne t = ±k?",
                "answer": {"type": "number", "value": float(k), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Hvad er y'(0)?",
                "answer": {"type": "number", "value": float(-3 * k * k), "tolerance": 0.0},
            },
        ],
        "solution": [
            f"y'(t) = 3t^2 - {3*k*k}.",
            f"3t^2 - {3*k*k} = 0 giver t^2 = {k*k}.",
            f"Banekurven har vandret tangent for t = -{k} og t = {k}.",
        ],
    }


def template_inverse_linear(rng: random.Random) -> Task:
    a = rng.choice([-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6])
    b = rng.randint(-12, 12)

    m = 1 / a
    n = -b / a
    expression = _linear_tex(a, b)

    return {
        "topic": "Funktioner",
        "subtype": "omvendt_funktion",
        "difficulty": 2,
        "points": 10,
        "signature": ("inverse", a, b),
        "prompt": (
            f"Funktionen $f$ er givet ved\n\n$$f(x)={expression}.$$\n\n"
            "Bestem den omvendte funktion på formen $f^{-1}(x)=mx+n$. "
            "Angiv svaret som `m,n`."
        ),
        "answer": {
            "type": "pair",
            "values": [m, n],
            "labels": ["m", "n"],
            "tolerance": 0.01,
        },
        "hints": [
            "Sæt y = ax + b og isoler x.",
            "Byt derefter rundt på x og y.",
            "f^(-1)(x) = (x-b)/a.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Hvad er 1/a?",
                "answer": {"type": "number", "value": m, "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Hvad er -b/a?",
                "answer": {"type": "number", "value": n, "tolerance": 0.01},
            },
        ],
        "solution": [
            f"y = {expression} giver x = (y - ({b}))/{a}.",
            "Efter ombytning af x og y fås f^(-1)(x) = (x-b)/a.",
            f"Dermed m = {_fmt(m)} og n = {_fmt(n)}.",
        ],
    }


def template_parabola_area(rng: random.Random) -> Task:
    k = rng.randint(2, 12)
    scale = rng.randint(1, 6)
    area = scale * (2 * k**3) / 3
    factor = "" if scale == 1 else f"{scale}"

    return {
        "topic": "Integralregning",
        "subtype": "parameter_og_areal",
        "difficulty": 3,
        "points": 10,
        "signature": ("parabola_area", scale, k),
        "prompt": (
            "Funktionen er givet ved\n\n"
            f"$$f(x)={factor}(k^2-x^2),\\quad k>0.$$\n\n"
            "Grafen afgrænser i første kvadrant sammen med akserne et område $M$.\n\n"
            f"Arealet af $M$ er ${_fmt_dk(area, 2)}$. Bestem $k$."
        ),
        "answer": {"type": "number", "value": float(k), "tolerance": 0.01},
        "hints": [
            "I første kvadrant går x fra 0 til k.",
            "Arealet er integralet af funktionen fra 0 til k.",
            "Det giver A = 2*a*k^3/3, hvor a er koefficienten foran parentesen.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn 3A/(2a).",
                "answer": {
                    "type": "number",
                    "value": float((3 * area) / (2 * scale)),
                    "tolerance": 0.01,
                },
            },
            {
                "prompt": "Mellemregning 2: Hvad er k^3?",
                "answer": {"type": "number", "value": float(k**3), "tolerance": 0.01},
            },
        ],
        "solution": [
            f"A = integral_0^k {scale}(k^2 - x^2) dx = {scale}*2k^3/3.",
            f"Sæt {scale}*2k^3/3 = {_fmt(area, 2)}. Så er k^3 = {k**3}.",
            f"Da k > 0, er k = {k}.",
        ],
    }


def template_antiderivative(rng: random.Random) -> Task:
    m = rng.choice([-8, -6, -4, -2, 2, 4, 6, 8])
    n = rng.randint(-9, 9)
    expression = _join_terms_tex(r"\mathrm{e}^x", _coef_var_tex(m, "x"), _tex_num(n) if n else "")
    quad_coef = m / 2

    return {
        "topic": "Integralregning",
        "subtype": "stamfunktion",
        "difficulty": 2,
        "points": 10,
        "signature": ("antiderivative", m, n),
        "prompt": (
            "En funktion er givet ved\n\n"
            f"$$f(x)={expression}.$$\n\n"
            "En stamfunktion kan skrives som $F(x)=A\\mathrm{e}^x+Bx^2+Cx+k$. "
            "Bestem $A$, $B$ og $C$."
        ),
        "answer": {
            "type": "tuple",
            "values": [1.0, quad_coef, float(n)],
            "labels": ["A", "B", "C"],
            "tolerance": 0.01,
        },
        "hints": [
            "En stamfunktion til e^x er e^x.",
            "En stamfunktion til mx er (m/2)x^2.",
            "En stamfunktion til en konstant n er nx.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Hvad er koefficienten foran x^2 i F(x)?",
                "answer": {"type": "number", "value": quad_coef, "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Hvad er koefficienten foran x i F(x)?",
                "answer": {"type": "number", "value": float(n), "tolerance": 0.01},
            },
        ],
        "solution": [
            "Integral af e^x er e^x.",
            f"Integral af {_coef_var_tex(m, 'x')} er {_coef_factor_tex(quad_coef, 'x^2')}.",
            (
                "Integral af 0 er en konstant."
                if n == 0
                else f"Integral af {n} er {_coef_var_tex(n, 'x')}."
            ),
            f"Derfor er A = 1, B = {_fmt(quad_coef)} og C = {n}.",
        ],
    }


def _product_derivative_option(n: int, k: int, variant: str) -> str:
    exp = rf"\mathrm{{e}}^{{{_exp_arg_tex(k)}}}"
    x_n = _power_tex("x", n)
    x_prev = _power_tex("x", n - 1)
    if variant == "correct":
        inside = _join_terms_tex(_coef_factor_tex(n, x_prev), _coef_factor_tex(k, x_n))
    elif variant == "minus":
        inside = _join_terms_tex(_coef_factor_tex(n, x_prev), _coef_factor_tex(-k, x_n))
    elif variant == "swapped":
        inside = _join_terms_tex(_coef_factor_tex(1, x_n), _coef_factor_tex(k, x_prev))
    else:
        inside = _coef_factor_tex(k, x_n)
    return rf"$f'(x)={exp}\left({inside}\right)$"


def template_product_rule(rng: random.Random) -> Task:
    n = rng.randint(2, 5)
    k = rng.randint(1, 4)
    f_expr = rf"x^{n}\mathrm{{e}}^{{{_exp_arg_tex(k)}}}"
    options = [
        _product_derivative_option(n, k, "correct"),
        _product_derivative_option(n, k, "minus"),
        _product_derivative_option(n, k, "swapped"),
        _product_derivative_option(n, k, "chain_only"),
    ]
    shuffled, correct_idx = _shuffle_options(rng, options, 0)

    return {
        "topic": "Differentialregning",
        "subtype": "produktregel",
        "difficulty": 3,
        "points": 10,
        "signature": ("product_rule", n, k, tuple(shuffled)),
        "prompt": (
            "En funktion er givet ved\n\n"
            f"$$f(x)={f_expr}.$$\n\n"
            "Vælg det korrekte udtryk for $f'(x)$."
        ),
        "answer": _choice_payload(shuffled, correct_idx),
        "hints": [
            "Brug produktreglen: (uv)' = u'v + uv'.",
            f"Den afledede af x^{n} er {n}x^{n-1}.",
            f"Den afledede af {_exp_plain(k)} er {_coef_exp_plain(k)}.",
        ],
        "step_checks": [
            {
                "prompt": f"Mellemregning 1: Hvad er eksponenten i den afledede af x^{n}?",
                "answer": {"type": "number", "value": float(n - 1), "tolerance": 0.0},
            },
            {
                "prompt": f"Mellemregning 2: Hvad er koefficienten fra kædereglen for {_exp_plain(k)}?",
                "answer": {"type": "number", "value": float(k), "tolerance": 0.0},
            },
        ],
        "solution": [
            f"Sæt u = {_power_tex('x', n)} og v = {_exp_plain(k)}.",
            f"u' = {_coef_factor_tex(n, _power_tex('x', n - 1))}, og v' = {_coef_exp_plain(k)}.",
            "Derfor er f'(x) = "
            f"{_exp_plain(k)}({_join_terms_tex(_coef_factor_tex(n, _power_tex('x', n - 1)), _coef_factor_tex(k, _power_tex('x', n)))}).",
        ],
    }


def template_two_variables(rng: random.Random) -> Task:
    a = rng.choice([1, 2, 3, 4])
    b = rng.choice([-5, -4, -3, -2, 2, 3, 4, 5])
    c = rng.choice([-3, -2, -1, 1, 2, 3])
    x0 = rng.choice([-2, -1, 1, 2, 3])
    y0 = rng.choice([-2, -1, 1, 2, 3])
    fx = 2 * a * x0 + b * y0
    fy = b * x0 + 2 * c * y0
    expression = _join_terms_tex(
        _coef_factor_tex(a, "x^2"),
        _coef_factor_tex(b, "xy"),
        _coef_factor_tex(c, "y^2"),
    )

    return {
        "topic": "Funktioner af to variable",
        "subtype": "partielle_afledede",
        "difficulty": 3,
        "points": 10,
        "signature": ("two_variables", a, b, c, x0, y0),
        "prompt": (
            "En funktion af to variable er givet ved\n\n"
            f"$$f(x,y)={expression}.$$\n\n"
            f"Bestem $f_x({x0},{y0})$ og $f_y({x0},{y0})$. Angiv svaret som `fx,fy`."
        ),
        "answer": {
            "type": "pair",
            "values": [float(fx), float(fy)],
            "labels": ["f_x", "f_y"],
            "tolerance": 0.01,
        },
        "hints": [
            "Når du finder f_x, betragtes y som en konstant.",
            "Når du finder f_y, betragtes x som en konstant.",
            "Indsæt punktet til sidst.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn f_x i punktet.",
                "answer": {"type": "number", "value": float(fx), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Beregn f_y i punktet.",
                "answer": {"type": "number", "value": float(fy), "tolerance": 0.01},
            },
        ],
        "solution": [
            f"f_x(x,y) = {_join_terms_tex(_coef_var_tex(2*a, 'x'), _coef_var_tex(b, 'y'))}.",
            f"f_y(x,y) = {_join_terms_tex(_coef_var_tex(b, 'x'), _coef_var_tex(2*c, 'y'))}.",
            f"Indsat i ({x0},{y0}) fås f_x = {fx} og f_y = {fy}.",
        ],
    }


def template_quadratic_vertex(rng: random.Random) -> Task:
    a = rng.choice([1, 2, 3])
    h = rng.randint(-4, 4)
    k = rng.randint(-6, 8)
    b = -2 * a * h
    c = a * h * h + k
    expression = _quadratic_tex(a, b, c)

    return {
        "topic": "Funktioner",
        "subtype": "toppunkt",
        "difficulty": 2,
        "points": 10,
        "signature": ("quadratic_vertex", a, h, k),
        "prompt": (
            "Et andengradspolynomium er givet ved\n\n"
            f"$$f(x)={expression}.$$\n\n"
            "Bestem toppunktets koordinater. Angiv svaret som `x,y`."
        ),
        "answer": {
            "type": "pair",
            "values": [float(h), float(k)],
            "labels": ["x", "y"],
            "tolerance": 0.01,
        },
        "hints": [
            "Førstekoordinaten til toppunktet er -b/(2a).",
            "Andenkoordinaten findes ved at indsætte x-værdien i f.",
            "Tjek fortegnet på b-leddet omhyggeligt.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn toppunktets x-koordinat.",
                "answer": {"type": "number", "value": float(h), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Beregn f(x_T).",
                "answer": {"type": "number", "value": float(k), "tolerance": 0.01},
            },
        ],
        "solution": [
            f"x_T = -({b})/(2*{a}) = {h}.",
            f"f({h}) = {k}.",
            f"Toppunktet er ({h}, {k}).",
        ],
    }


def template_parametric_line(rng: random.Random) -> Task:
    x0 = rng.randint(-5, 5)
    y0 = rng.randint(-5, 5)
    u = rng.choice([i for i in range(-6, 7) if i != 0])
    v = rng.choice([i for i in range(-6, 7) if i != 0])
    t0 = rng.randint(-3, 4)
    on_line = rng.choice([True, False])
    px = x0 + t0 * u
    py = y0 + t0 * v
    if not on_line:
        py += rng.choice([1, 2, -1, -2])
    correct = "Ja" if on_line else "Nej"
    options = ["Ja", "Nej"]
    correct_idx = 0 if on_line else 1

    return {
        "topic": "Analytisk geometri",
        "subtype": "parameterfremstilling",
        "difficulty": 2,
        "points": 10,
        "signature": ("param_line", x0, y0, u, v, t0, on_line),
        "prompt": (
            "En linje $l$ er givet ved parameterfremstillingen\n\n"
            f"$$\\begin{{pmatrix}}x\\\\y\\end{{pmatrix}}="
            f"\\begin{{pmatrix}}{x0}\\\\{y0}\\end{{pmatrix}}"
            f"+t\\begin{{pmatrix}}{u}\\\\{v}\\end{{pmatrix}}.$$\n\n"
            f"Undersøg, om punktet $P({px},{py})$ ligger på linjen."
        ),
        "answer": _choice_payload(options, correct_idx),
        "hints": [
            "Brug x-koordinaten til at finde en mulig t-værdi.",
            "Indsæt samme t-værdi i y-koordinaten.",
            "Punktet ligger kun på linjen, hvis begge koordinater passer.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Find t ud fra x-koordinaten.",
                "answer": {"type": "number", "value": float(t0), "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Hvilken y-værdi giver denne t-værdi på linjen?",
                "answer": {
                    "type": "number",
                    "value": float(y0 + t0 * v),
                    "tolerance": 0.01,
                },
            },
        ],
        "solution": [
            f"Fra x-koordinaten fås t = {t0}.",
            f"Denne t-værdi giver y = {y0 + t0 * v}.",
            f"Det oplyste punkt har y = {py}. Svaret er derfor: {correct}.",
        ],
    }


def template_combinations(rng: random.Random) -> Task:
    n = rng.randint(6, 25)
    r = rng.randint(2, min(6, n - 1))
    answer = _n_choose_r(n, r)

    return {
        "topic": "Kombinatorik",
        "subtype": "kombinationer",
        "difficulty": 2,
        "points": 10,
        "signature": ("combinations", n, r),
        "prompt": (
            f"En café sælger {n} forskellige slags kage.\n\n"
            f"En elev vil vælge {r} forskellige slags. På hvor mange måder kan valget ske?"
        ),
        "answer": {"type": "number", "value": float(answer), "tolerance": 0.0},
        "hints": [
            "Rækkefølgen betyder ikke noget.",
            "Brug kombinationer: nCr.",
            "Formlen er n!/(r!(n-r)!).",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Hvad er n?",
                "answer": {"type": "number", "value": float(n), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Hvad er r?",
                "answer": {"type": "number", "value": float(r), "tolerance": 0.0},
            },
        ],
        "solution": [
            f"Der skal vælges {r} ud af {n}, og rækkefølgen er ligegyldig.",
            f"Antallet er C({n},{r}) = {answer}.",
        ],
    }


def _generate_from_template(
    rng: random.Random, template_fn, amount: int, global_seen: set
) -> List[Task]:
    collected: List[Task] = []
    local_seen = set()
    tries = 0
    max_tries = amount * 300

    while len(collected) < amount and tries < max_tries:
        tries += 1
        task = template_fn(rng)
        signature = task["signature"]

        if signature in local_seen or signature in global_seen:
            continue

        local_seen.add(signature)
        global_seen.add(signature)
        collected.append(task)

    if len(collected) < amount:
        raise RuntimeError(
            f"Kunne ikke generere nok opgaver for template {template_fn.__name__}: "
            f"{len(collected)}/{amount}."
        )

    return collected


def create_task_bank(total_tasks: int = 1200, seed: int = 20260228) -> List[Task]:
    if total_tasks < 50:
        raise ValueError("total_tasks skal være mindst 50")

    rng = random.Random(seed)

    templates = [
        template_harmonic,
        template_integral_area,
        template_zero_product,
        template_tangent,
        template_log_tangent,
        template_diff_eq_choice,
        template_diff_eq_solution_check,
        template_algebra_value,
        template_fraction_reduction,
        template_monotonicity,
        template_normal_prob,
        template_normal_exceptional,
        template_vector_axis,
        template_vector_evaluate,
        template_vector_horizontal_tangent,
        template_inverse_linear,
        template_parabola_area,
        template_antiderivative,
        template_product_rule,
        template_two_variables,
        template_quadratic_vertex,
        template_parametric_line,
        template_combinations,
    ]

    base_count = total_tasks // len(templates)
    remainder = total_tasks % len(templates)

    all_tasks: List[Task] = []
    global_seen = set()

    for idx, template_fn in enumerate(templates):
        amount = base_count + (1 if idx < remainder else 0)
        all_tasks.extend(_generate_from_template(rng, template_fn, amount, global_seen))

    rng.shuffle(all_tasks)

    for i, task in enumerate(all_tasks, start=1):
        task["id"] = f"DP1-{i:04d}"
        task.pop("signature", None)

    return all_tasks
