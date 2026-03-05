from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Sequence, Tuple

Task = Dict[str, Any]


def _fmt(value: float, digits: int = 3) -> str:
    if abs(value - round(value)) < 1e-10:
        return str(int(round(value)))
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


def _choice_payload(options: Sequence[str], correct_index: int) -> Dict[str, Any]:
    labels = ["A", "B", "C", "D"]
    return {
        "type": "choice",
        "options": [{"id": labels[i], "text": options[i]} for i in range(len(options))],
        "correct": labels[correct_index],
    }


def _normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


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
    shift = rng.randint(-4, 4)
    phase = f" + {shift}" if shift >= 0 else f" - {abs(shift)}"
    period = 2 * math.pi / b

    return {
        "topic": "Trigonometriske funktioner",
        "subtype": "amplitude_og_periode",
        "difficulty": 2,
        "points": 10,
        "signature": ("harmonic", amp, b, shift),
        "prompt": (
            "En harmonisk svingning er givet ved\n"
            f"f(x) = {amp} * sin({b}x{phase}).\n"
            "Bestem amplituden A og perioden T (angiv T med 3 decimaler)."
        ),
        "answer": {
            "type": "pair",
            "values": [float(amp), period],
            "labels": ["A", "T"],
            "tolerance": 0.01,
        },
        "hints": [
            "Amplituden er tallet foran sinus.",
            "Perioden findes som T = 2*pi / b.",
            "Her er b koefficienten foran x inde i parentesen.",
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
            f"A = {amp}.",
            f"b = {b}, så T = 2*pi/{b} = {_fmt(period)}.",
        ],
    }


def template_integral_area(rng: random.Random) -> Task:
    a = rng.randint(1, 9)
    scale = rng.randint(1, 4)
    upper = rng.randint(2, 7)

    area = 2 * scale * (math.sqrt(upper**2 + a) - math.sqrt(a))
    ub = upper**2 + a

    return {
        "topic": "Integralregning",
        "subtype": "substitution_og_areal",
        "difficulty": 3,
        "points": 10,
        "signature": ("integral", a, scale, upper),
        "prompt": (
            "En funktion er givet ved\n"
            f"f(x) = {scale} * (2x / sqrt(x^2 + {a})).\n"
            "Bestem arealet af området under grafen fra x = 0 til x = "
            f"{upper}."
        ),
        "answer": {"type": "number", "value": area, "tolerance": 0.02},
        "hints": [
            "Brug substitutionen u = x^2 + a.",
            "En stamfunktion er F(x) = 2*scale*sqrt(x^2 + a).",
            "Arealet findes som F(upper) - F(0).",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn u(upper) = upper^2 + a.",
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
            f"U-substitution: u = x^2 + {a}, du = 2x dx.",
            f"Stamfunktion: F(x) = {2 * scale}*sqrt(x^2 + {a}).",
            (
                "Areal = F("
                f"{upper}) - F(0) = {2 * scale}*(sqrt({upper**2 + a}) - sqrt({a}))"
                f" = {_fmt(area)}."
            ),
        ],
    }


def template_zero_product(rng: random.Random) -> Task:
    power = rng.randint(2, 5)
    p = rng.choice([-8, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 8])
    q = rng.choice([-12, -10, -8, -6, -4, -2, 2, 4, 6, 8, 10, 12])
    root = -q / p

    return {
        "topic": "Ligninger",
        "subtype": "nulprodukt",
        "difficulty": 2,
        "points": 10,
        "signature": ("zero_product", power, p, q),
        "prompt": (
            "Løs ligningen\n"
            f"x^{power} * ({p}x + {q}) = 0.\n"
            "Angiv løsningerne som en mængde, fx: 0,2"
        ),
        "answer": {
            "type": "set",
            "values": sorted({0.0, root}),
            "tolerance": 0.01,
        },
        "hints": [
            "Brug nulreglen: et produkt er 0, hvis mindst en faktor er 0.",
            f"Første faktor giver x = 0 (med multiplicitet {power}).",
            f"Anden faktor giver {p}x + {q} = 0.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Løs den lineære ligning p*x + q = 0.",
                "answer": {"type": "number", "value": root, "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Angiv roden fra x^n = 0.",
                "answer": {"type": "number", "value": 0.0, "tolerance": 0.0},
            },
        ],
        "solution": [
            f"x^{power} = 0 giver x = 0.",
            f"{p}x + {q} = 0 giver x = {_fmt(root)}.",
            "Løsningsmængde: {0, anden rod}.",
        ],
    }


def template_tangent(rng: random.Random) -> Task:
    a = rng.randint(-4, 4)
    b = rng.randint(1, 4)
    c = rng.randint(-6, 8)
    slope = a + b

    return {
        "topic": "Differentialregning",
        "subtype": "tangent_i_punkt",
        "difficulty": 2,
        "points": 10,
        "signature": ("tangent", a, b, c),
        "prompt": (
            "En funktion er givet ved\n"
            f"f(x) = {a}x + sin({b}x) + {c}.\n"
            "Bestem ligningen for tangenten i punktet x = 0. "
            "Angiv som m,b hvor y = m*x + b."
        ),
        "answer": {
            "type": "pair",
            "values": [float(slope), float(c)],
            "labels": ["m", "b"],
            "tolerance": 0.01,
        },
        "hints": [
            "Find f'(x) og beregn f'(0) for at få hældningen.",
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
            f"f'(x) = {a} + {b}*cos({b}x).",
            f"f'(0) = {a} + {b} = {slope}.",
            f"f(0) = {c}, så tangent: y = {slope}x + {c}.",
        ],
    }


def template_diff_eq_choice(rng: random.Random) -> Task:
    cooling = rng.choice([True, False])

    if cooling:
        env_temp = rng.randint(18, 26)
        k = rng.choice([0.01, 0.015, 0.02, 0.03, 0.04, 0.05])
        k_txt = _fmt(k, 3)
        correct = f"f'(t) = {k_txt}*({env_temp} - f(t))"
        distractors = [
            f"f'(t) = {k_txt}*(f(t) - {env_temp})",
            f"f'(t) = -{k_txt}*f(t)",
            f"f'(t) = {env_temp} - {k_txt}*t",
        ]
        prompt = (
            "I en model for afkøling er væksthastigheden proportional med forskellen "
            "mellem omgivelsernes temperatur og vandbadets temperatur.\n"
            f"Omgivelserne er {env_temp} grader, og proportionalitetskonstanten er {k_txt}.\n"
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
                "prompt": "Mellemregning 2: Skal fortegnet foran (ligevægt - f(t)) være + eller -? Svar med + eller -.",
                "answer": {"type": "text", "value": "+"},
            },
        ]
        hints = [
            "Ved afkøling skal f(t) bevæge sig mod omgivelsernes temperatur.",
            "Udtrykket i parentes bør blive 0 i ligevægt.",
            "Brug Newtons afkølingslov: f'(t) = k*(T_omg - f(t)).",
        ]
        solution = [
            "Differensen til ligevægt er (T_omg - f(t)).",
            f"Her er T_omg = {env_temp} og k = {k_txt}.",
            f"Derfor: {correct}.",
        ]
    else:
        k = rng.choice([-0.4, -0.3, -0.2, 0.2, 0.3, 0.4])
        k_txt = _fmt(k, 3)
        correct = f"y' = {k_txt}*y"
        distractors = [
            f"y' = {k_txt} + y",
            f"y' = -{k_txt}*y",
            f"y' = {k_txt}*x",
        ]
        prompt = (
            "En størrelse y har en væksthastighed, der er proportional med den aktuelle værdi y.\n"
            f"Proportionalitetskonstanten er {k_txt}.\n"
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
            "Proportionalitet med den aktuelle mængde giver y' = k*y.",
            f"Her er k = {k_txt}, så {correct}.",
        ]

    options = [correct] + distractors
    shuffled, correct_idx = _shuffle_options(rng, options, 0)

    return {
        "topic": "Differentialligninger",
        "subtype": "modelvalg",
        "difficulty": 3,
        "points": 10,
        "signature": ("diff_eq_choice", cooling, tuple(shuffled)),
        "prompt": prompt,
        "answer": _choice_payload(shuffled, correct_idx),
        "hints": hints,
        "step_checks": steps,
        "solution": solution,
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
            "Reducer udtrykket\n"
            "(6a*(a^2 + b^2 + 2ab)) / (2*(a+b))\n"
            f"og bestem værdien for a = {a} og b = {b}."
        ),
        "answer": {"type": "number", "value": float(reduced_value), "tolerance": 0.01},
        "hints": [
            "a^2 + b^2 + 2ab kan skrives som (a+b)^2.",
            "Forkort en faktor (a+b) i tæller og nævner.",
            "Det reducerede udtryk bliver 3*a*(a+b).",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Beregn (a+b).",
                "answer": {"type": "number", "value": float(a + b), "tolerance": 0.0},
            },
            {
                "prompt": "Mellemregning 2: Beregn 3*a.",
                "answer": {"type": "number", "value": float(3 * a), "tolerance": 0.0},
            },
        ],
        "solution": [
            "a^2 + b^2 + 2ab = (a+b)^2.",
            "Udtrykket reduceres til 3*a*(a+b).",
            f"Indsat: 3*({a})*({a+b}) = {reduced_value}.",
        ],
    }


def template_monotonicity(rng: random.Random) -> Task:
    p = rng.choice([i for i in range(-8, 9) if i != 0])
    q = rng.randint(-6, 6)
    c = rng.randint(1, 5)
    split = -p / 2
    split_txt = _fmt(split)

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
            "En funktion er givet ved\n"
            f"f(x) = {c}*e^(x^2 + {p}x + {q}).\n"
            "Vælg den korrekte beskrivelse af monotoniforholdene."
        ),
        "answer": _choice_payload(shuffled, correct_idx),
        "hints": [
            "Brug at e^(...) altid er positiv.",
            "Fortegnet af f'(x) styres af faktoren (2x + p).",
            "Skiftet sker ved 2x + p = 0.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Løs 2x + p = 0. Angiv x.",
                "answer": {"type": "number", "value": split, "tolerance": 0.01},
            },
            {
                "prompt": "Mellemregning 2: Hvad er fortegnet af (2x+p) for x langt større end split? Svar med + eller -.",
                "answer": {"type": "text", "value": "+"},
            },
        ],
        "solution": [
            f"f'(x) = {c}*e^(x^2 + {p}x + {q})*(2x + {p}).",
            "Eksponentialleddet er positivt, så fortegnet bestemmes af (2x+p).",
            f"Skiftpunkt: x = {split_txt}.",
            "Dermed aftagende før skiftpunkt og voksende efter.",
        ],
    }


def template_normal_prob(rng: random.Random) -> Task:
    mu = rng.randint(130, 220)
    sigma = rng.randint(8, 24)

    z1 = rng.choice([-1.9, -1.6, -1.3, -1.1, -0.9, -0.7])
    z2 = rng.choice([0.5, 0.7, 0.9, 1.1, 1.3, 1.6, 1.9])
    low = mu + z1 * sigma
    high = mu + z2 * sigma

    if low > high:
        low, high = high, low
        z1, z2 = z2, z1

    probability = _normal_cdf(z2) - _normal_cdf(z1)
    percent = 100 * probability

    return {
        "topic": "Sandsynlighed og statistik",
        "subtype": "normalfordeling",
        "difficulty": 3,
        "points": 10,
        "signature": ("normal", mu, sigma, z1, z2),
        "prompt": (
            "En stokastisk variabel X er normalfordelt med\n"
            f"middelværdi mu = {mu} og spredning sigma = {sigma}.\n"
            f"Bestem P({_fmt(low, 1)} <= X <= {_fmt(high, 1)}).\n"
            "Svar i procent med mindst 1 decimal."
        ),
        "answer": {"type": "number", "value": percent, "tolerance": 0.25},
        "hints": [
            "Standardiser med z = (x-mu)/sigma.",
            "Brug tabellen/formelsamlingen: P(a<=X<=b) = Phi(z2)-Phi(z1).",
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


def template_vector_axis(rng: random.Random) -> Task:
    roots = rng.sample([-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5], 2)
    r1, r2 = roots[0], roots[1]
    while abs(r1) == abs(r2):
        roots = rng.sample([-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5], 2)
        r1, r2 = roots[0], roots[1]

    a = rng.randint(-3, 8)
    x_values = sorted([r1 * r1 + a, r2 * r2 + a])

    b = -(r1 + r2)
    c = r1 * r2

    return {
        "topic": "Vektorfunktioner",
        "subtype": "skæring_med_førsteakse",
        "difficulty": 3,
        "points": 10,
        "signature": ("vector_axis", r1, r2, a),
        "prompt": (
            "En vektorfunktion er givet ved\n"
            f"s(t) = (t^2 + {a}, t^2 + {b}t + {c}).\n"
            "Bestem x-koordinaterne til banekurvens skæringspunkter med førsteaksen.\n"
            "Angiv svaret som mængde, fx: 1,4"
        ),
        "answer": {"type": "set", "values": x_values, "tolerance": 0.01},
        "hints": [
            "Skæring med førsteaksen betyder y(t) = 0.",
            "Løs andengradsligningen i t.",
            "Indsæt t-værdierne i x(t) = t^2 + a.",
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
            f"y(t) = t^2 + {b}t + {c} = 0 giver t = {r1} og t = {r2}.",
            f"x({r1}) = {r1*r1+a}, x({r2}) = {r2*r2+a}.",
            f"x-koordinater: {x_values[0]} og {x_values[1]}.",
        ],
    }


def template_inverse_linear(rng: random.Random) -> Task:
    a = rng.choice([-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6])
    b = rng.randint(-12, 12)

    m = 1 / a
    n = -b / a

    return {
        "topic": "Funktioner",
        "subtype": "omvendt_funktion",
        "difficulty": 2,
        "points": 10,
        "signature": ("inverse", a, b),
        "prompt": (
            f"Funktionen f er givet ved f(x) = {a}x + {b}.\n"
            "Bestem den omvendte funktion f^(-1)(x) på formen m*x + n.\n"
            "Angiv som m,n."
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
            f"y = {a}x + {b} => x = (y - {b})/{a}.",
            "Byt x og y: f^(-1)(x) = (x-b)/a.",
            f"Dermed m = {_fmt(m)} og n = {_fmt(n)}.",
        ],
    }


def template_parabola_area(rng: random.Random) -> Task:
    k = rng.randint(2, 9)
    area = (2 * k**3) / 3

    return {
        "topic": "Integralregning",
        "subtype": "parameter_og_areal",
        "difficulty": 3,
        "points": 10,
        "signature": ("parabola_area", k),
        "prompt": (
            "Funktionen er givet ved f(x) = k^2 - x^2, hvor k > 0.\n"
            "Grafen afgrænser i første kvadrant sammen med akserne et område M.\n"
            f"Arealet af M er {_fmt(area, 2)}. Bestem k."
        ),
        "answer": {"type": "number", "value": float(k), "tolerance": 0.01},
        "hints": [
            "I første kvadrant går x fra 0 til k.",
            "Arealet er integralet af (k^2 - x^2) fra 0 til k.",
            "Det giver A = 2*k^3/3.",
        ],
        "step_checks": [
            {
                "prompt": "Mellemregning 1: Opskriv arealformlen A som funktion af k.",
                "answer": {"type": "text", "value": "2k^3/3"},
            },
            {
                "prompt": "Mellemregning 2: Beregn (3/2)*A.",
                "answer": {
                    "type": "number",
                    "value": float((3 / 2) * area),
                    "tolerance": 0.01,
                },
            },
        ],
        "solution": [
            "A = integral_0^k (k^2 - x^2) dx = [k^2*x - x^3/3]_0^k = 2*k^3/3.",
            f"Sæt 2*k^3/3 = {_fmt(area, 2)} => k^3 = {k**3} => k = {k}.",
        ],
    }


def _generate_from_template(
    rng: random.Random, template_fn, amount: int, global_seen: set
) -> List[Task]:
    collected: List[Task] = []
    local_seen = set()
    tries = 0
    max_tries = amount * 200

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


def create_task_bank(total_tasks: int = 1000, seed: int = 20260228) -> List[Task]:
    if total_tasks < 50:
        raise ValueError("total_tasks skal være mindst 50")

    rng = random.Random(seed)

    templates = [
        template_harmonic,
        template_integral_area,
        template_zero_product,
        template_tangent,
        template_diff_eq_choice,
        template_algebra_value,
        template_monotonicity,
        template_normal_prob,
        template_vector_axis,
        template_inverse_linear,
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

