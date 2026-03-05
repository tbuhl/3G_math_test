# Mat A Delprøve 1 - Streamlit

Denne app laver en lokal opgavedatabase med delprøve-1 opgaver (Matematik A, 3.g-niveau) og viser dem i en gamificeret træningsapp.

## Funktioner

- Opgaver med 10 point pr. opgave
- Opgavetyper fra delprøve 1 (algebra, ligninger, differentialregning, integral, monotoni, normalfordeling, vektorfunktioner, trigonometriske funktioner)
- Gamification:
  - XP, level, streak, badge
  - Første hint gratis
  - Flere hints koster point i opgaven
- Mellemregnings-tjek undervejs
- Karakterestimat på 7-trinsskalaen via normeret 250-point skala

## Installation

```bash
python -m pip install -r requirements.txt
```

## Byg database

```bash
python scripts/build_db.py
```

Det opretter:

- `data/delprove1_tasks.db`
- `data/delprove1_tasks.json`

## Kør app

```bash
python -m streamlit run app.py
```

Karakterestimatet i appen er vejledende. Pointgrænser varierer i praksis mellem konkrete sæt.

## Kilder til karakterlogik

- 7-trinsskalaens officielle karakterer: UVM, "Karakterer på 7-trinsskalaen"
  - https://www.uvm.dk/uddannelsessystemet/7-trins-skalaen/karakterer-paa-7-trins-skalaen
- Omsætningstabeller (point -> karakter) for matematik A stx 2020-2025:
  - https://polspy.org/dk/dokumenter/1173961
  - (PolSpy gengiver ministeriets svar med tabel fra FT-dokumentet)
