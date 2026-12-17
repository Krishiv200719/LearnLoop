# LearnLoop: Adaptive Assessment Platform for 200 Schools

Case Study 40, Software Engineering & Project Management (B.Tech CSE, Semester III).

| Path | What it is |
|---|---|
| `LearnLoop Project Report.pdf` | The six deliverables: TDD evidence pack, SRS, design pack, quality metrics, agile artefacts, BDD scenarios & pipeline |
| `LearnLoop Study Guide.pdf` | Plain-language guide to the project and the subject, with viva questions |
| `app/` | Streamlit frontend |
| `prototype/` | Rule engine (`learnloop_core.py`), its 50 automated tests (`test_learnloop.py`), the latest test log, and the BDD scenarios (`features/`) |
| `diagrams/` | All diagrams as PNG |
| `.github/workflows/ci.yml` | CI pipeline: a failing progression test or BDD scenario blocks release |
| `build/` | Scripts that regenerate the diagrams, the report and the study guide; `guide.html` is the study guide's source |
| `SE_Krishiv.pdf` | The case study brief |

## Run the app

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

You can also run `streamlit run streamlit_app.py` from inside `app/`; the theme file is in both places. The app opens at http://localhost:8501. If you change the theme, edit both `.streamlit/config.toml` and `app/.streamlit/config.toml`.

## Run the tests

```bash
cd prototype && python -m unittest test_learnloop -v
```

BDD scenarios (needs `behave`):

```bash
cd prototype && behave features
```

## Rebuild the report, diagrams and guide

```bash
python build/diagrams.py
python build/report.py
python build/guide.py
```

`report.py` runs the tests, the BDD scenarios and the coverage check, and re-runs each TDD stage against the earlier versions of the code, so every result in the report comes from a real run. Printing to PDF uses Google Chrome.

## Deploy to Streamlit Community Cloud

Push this folder to a GitHub repository, then create an app at share.streamlit.io with the main file path `app/streamlit_app.py`.

## About the data

The app runs on 240 fictional students in 4 fictional schools, each simulated through the real rule engine. Changes last for one browser session; **Reset sample data** in the sidebar restores the sample.
