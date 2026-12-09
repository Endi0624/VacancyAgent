# VacancyAgent — end-to-end recruitment assessment

A single Python orchestrator performs all eight steps after one `New role: URL` command. It produces two candidate CSVs, skills, anonymous social copy and banner prompt, plus an audit and source evidence. No dependencies beyond Python 3.10+.

## Start on Windows
1. Extract the ZIP. Open the `VacancyAgent` folder.
2. For LLM mode, copy `.env.example` to `.env` and put your own OpenRouter key after `OPENROUTER_API_KEY=` (never share this file). Choose a model available to your account; default `openrouter/auto`. LLM calls may incur cost. The bundled demo also works without a key using local rules + TF-IDF text similarity.
3. Double-click `start_windows.bat` or run `python server.py` from the folder in PowerShell and open http://127.0.0.1:8000.
4. Paste one message, then click Run agent once:

```
New role: https://jobs.smartrecruiters.com/SevenSenders/744000165290759
```

The agent executes all eight steps without further input. Download `all_results.zip` from the results screen. To run without the interface: `python agent.py`.

## Sources and limits
- Live public SmartRecruiters API is attempted automatically; if unavailable, the exact demo URL uses the bundled paraphrased advert snapshot checked 9 December 2026. Other SmartRecruiters adverts require successful live retrieval and LLM extraction. The sample candidate database is intentionally limited to data engineering.
- Candidate records, names, employers, work email placeholders and profile URLs are synthetic. `example.invalid` links and email addresses are nonfunctional. Commute minutes are sample values for Alexanderplatz, not route estimates. Local and DE/CH searches operate on the same sample database, with duplicates excluded. No LinkedIn scraping or candidate contact.
- Previous employer evidence is a public source snapshot. One third-party profile lists current employment but is unverified; two are historical appointments. This is not a comprehensive or live verification of current staffing. See `previous_employers.txt` for URLs and evidence.
- The offline run uses text rules, TF-IDF scoring and template drafting. OpenRouter is optional and has not been tested with a live key in the build environment. In the UI the engine label identifies whether the LLM extraction worked. Matching is a demonstration, not a real hiring decision. Soft skills need human assessment. Nothing is posted or sent automatically.

## Public link (if required)
Create a GitHub repository and upload the source files (do not upload `.env` or real candidate data). A reviewer can download and run it locally. To publish a demo, create a Docker web service on a hosting provider such as Render, connect the repository and deploy using the included Dockerfile. If using Render, its assigned `PORT` is respected. Set `HOST=0.0.0.0` and optionally `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` as server environment variables. Do not expose a paid API key via an unrestricted public app; use private access or share the offline sample version publicly. A public deployment has not been created in this package. Hosting availability and pricing depend on the provider.

## One-take video (3–5 minutes)
- 0:00–0:40: Introduce the single agent and show the real public advert. Explain candidate records and commute data are samples as permitted by the assessment.
- 0:40–1:00: Open the interface and paste the starting message. Click Run agent once. Do not click anything else until the eight steps have completed.
- 1:00–2:00: Show the execution timeline, explaining the local search first, then the wider search, and alternative titles and employer evidence. If using LLM mode, show the engine indicator, never the API key.
- 2:00–3:20: Preview both CSVs and the required/desirable skills. Point out missing emails remain blank and sample emails are placeholders.
- 3:20–4:15: Preview the LinkedIn post and banner prompt, show the anonymous copy, and download all results. Finish by showing the execution report.

Record the actual run using Windows Snipping Tool screen recording or OBS. Do not simulate a live run or claim the sample contacts are real. Share the outputs from the recorded run, not an earlier run. If the engine says local fallback, disclose it.
