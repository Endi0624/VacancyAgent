# VacancyAgent 3.2 — dual-source, free-tier demo

One public job-ad URL or job title starts eight sequential server-side stages. No manual steps between start and results. Standard-library Python 3.10+; dashboard included. This is a recruitment research prototype, not an operational hiring system.

## Upgrade from 3.0 or 3.1 (Windows)
This ZIP contains the project files at its root, not an additional folder.
Stop the server with Ctrl+C. In the existing folder containing server.py run:

```powershell
Expand-Archive -LiteralPath "$HOME\Downloads\VacancyAgent_v3_2.zip" -DestinationPath "." -Force
python server.py
```

The archive contains no .env, secrets, results, or .git directory; your configuration and past results are not overwritten. If using a new PowerShell session and no .env file, set the two existing API keys again. Check http://127.0.0.1:8085/health for version 3.2. Re-run the same job before comparing timings.

## Improved job-title resolution in 3.2
- Common multilingual families include physicians, nurses, accountants, engineering and technical professions. Generic "Doctor" means a medical physician, not a university doctorate, dentist or veterinarian. Specific physician ranks are not interchangeable. A job request in a different language should use the advertised title where possible; this is not a universal translation dictionary.
- When no matching job exists in the public feed, two focused free-tier basic Tavily searches run in parallel, including a localized search. The agent considers up to eight distinct web pages and ranks relevant titles ahead of generic results. Each search uses one request from the configured quota; raw page content may increase latency.
- If a job page is blocked, Tavily's extracted page content can be used only if it contains a matching specific title plus actual requirements and job detail signals. Aggregated listings and mere search snippets are rejected. Availability of the extracted source is unverified, and the dashboard reports a warning. A supplied direct URL is never replaced with a different listing. Private links are blocked.
- Local extraction recognizes additional German/French requirement headings and explicit location/organization labels. The final extracted title is checked against the requested profession before creating results.
- All 24 automated tests use controlled local fixtures. No guarantee that live job boards or provider extraction will work on every link. For a live test try `New role: Doctor`, `New role: Assistenzarzt`, and an actual public hospital advert link.

## Performance changes retained from 3.1
- Default public HTTP request budget: 8 seconds; title-only search tries up to eight fallback URLs with four concurrent workers and selects the first usable matching advert (18-second waiting budget).
- Free OpenRouter AI request budget: 24 seconds per extraction. An explicit HTTP 400 response-format rejection can retry only within the same budget. Slow, invalid or timed-out responses do not trigger another full timeout. If a valid advert has explicit requirements, the local extraction fallback remains available. Otherwise the run fails with a clear reason rather than fabricating facts.
- Tavily basic search budget: 10 seconds. Germany and Switzerland searches are concurrent inside stage 3; the local stage always completes first.
- Employer research checks that excerpts contain the hiring company and a transition phrase before invoking the model, skipping an unnecessary AI request when none do. An absent employer history remains a warning. This does not verify current employment.
- The timeline shows the live elapsed time and the active task. The run report includes `performance` (advert fetch and extraction; employer search and extraction) and `public_search_diagnostics` (number of returned and accepted search results). It still exports every requested result when the workflow can complete.
- Optional environment controls: AD_HTTP_TIMEOUT=8, TITLE_LOOKUP_TIMEOUT=18, AI_TIMEOUT=24, SEARCH_TIMEOUT=10. Raise only the relevant timeout if a valid request is consistently being cut off; doing so can increase run duration. Time budgets limit waiting, not guarantees on an external provider's completion: an already-started request may finish in the background. No paid requests or new credentials are introduced. There is no live speed benchmark from this build environment. Short budgets can yield more partial results if providers are slow.
- 24 offline tests include timeout, no-slow-retry, parallel regional searches, first-usable advert selection and all original workflow/export tests.

## What's new
- Searches public LinkedIn professional-profile search results using Tavily Basic Search. No LinkedIn login, browser scraping, guessed contacts, or automated outreach. Results are **unverified public leads**, not verified candidates or job applicants. Only explicit role/location evidence is used; unknown values stay blank. Search can return no suitable leads. Titles, employers, and location in indexed excerpts may be stale.
- Separately generates role-specific fictional sample records and simulated commuting times. The real lead list never contains fictional candidates. A sample population is not evidence of people actually available for work.
- The local stage searches the office city first. Actual home-to-office commute times cannot be established from public profiles, so the real leads are labeled same-city / commute unknown. Only sample records are simulated as within 40 minutes. Germany and Switzerland are separately searched in stage 3. Duplicates are removed by normalized public profile URL.
- Public lead emails remain blank; the real with-email CSV is header-only. No licensed/verified work-email enrichment source is integrated. Sample emails are reserved example.invalid addresses. Do not contact them. The CSV schemas match the brief exactly.
- Employer history uses a public search query and OpenRouter extraction constrained to supplied evidence. Quoted evidence must appear in the retrieved search excerpt and mention both companies and transition language. No evidence means an explicit warning, not a fabricated history. A public search excerpt is not independently verified current employment.
- No paid OpenRouter web plugin, no paid-model auto routing. The model guard accepts openrouter/free or a :free model. Tavily uses basic search, no automatic depth upgrades, no paid extract calls. A local ledger reserves up to 900 calls/month; it can reset when the free host restarts. Keep the Tavily account on the free plan with paid overage disabled. Provider quotas apply independently of the ledger.
- Public job advert extraction supports SmartRecruiters, Greenhouse, Lever, JobPosting JSON-LD and general accessible HTML. Title-only inputs search the Arbeitnow public feed and then Tavily for real adverts. Unsupported, expired, login-only, blocked or JavaScript-only adverts can fail. No invented advert is substituted. Local fallback extracts explicit requirements where possible if free AI fails.

## One-time setup (free)
1. Keep your existing OpenRouter key. Use `openrouter/free`; do not use `openrouter/auto`.
2. Create a free Tavily account at https://app.tavily.com/ and copy an API key from the dashboard. See https://www.tavily.com/pricing for free allowance and terms. Do not enable paid overage or upgrade. This is required for live public candidate and employer research, but not for sample output. Neither key is requested between steps.
3. Extract the ZIP. Open the folder containing `server.py`, `agent.py`, `research.py`, `deadlines.py`, and `index.html`. Copy `.env.example` to `.env`, enter your keys, or use the PowerShell commands below. Never commit `.env` or real results to GitHub.

```powershell
$env:OPENROUTER_API_KEY = "YOUR_EXISTING_KEY"
$env:OPENROUTER_MODEL = "openrouter/free"
$env:TAVILY_API_KEY = "YOUR_FREE_TAVILY_KEY"
$env:ENABLE_WEB_SEARCH = "1"
$env:PORT = "8085"
python server.py
```
Open http://127.0.0.1:8085. If the port is occupied, use 8086. Enter `New role: Accountant` or a direct public job advert link and click Run agent once. If keys are missing, the dashboard shows the configuration and the run may finish with warnings (or fail honestly when an advert cannot be read). Configuration does not prove provider connectivity.

## Update the existing Render deployment
1. Replace the files in the **same GitHub folder** currently configured as Render Root Directory (likely `VacancyAgent`). Do not upload another nested folder. Include `title_resolution.py`, `deadlines.py` and `research.py` as well as `agent.py`, `server.py`, `index.html`, `Dockerfile`, `.dockerignore`, `.gitignore`, `README.md`, `.env.example`, and launcher. Do not upload the actual `.env`, keys, or generated results.
2. Render Environment variables: `HOST=0.0.0.0`, `OPENROUTER_API_KEY` (existing), `OPENROUTER_MODEL=openrouter/free`, `TAVILY_API_KEY` (new), `ENABLE_WEB_SEARCH=1`, `MONTHLY_SEARCH_LIMIT=900`, `MAX_RUNS_PER_HOUR=15`. Recommend `ACCESS_CODE` (a separate demo access code, not an API key); give it to the interviewer separately. Do not set PORT; Render sets it. Use Docker runtime, `./Dockerfile`, build context `.`, existing configured root directory, health path `/health`.
3. Manual Deploy > Clear build cache & deploy. Verify `/health` returns version 3.2 and candidate_mode both. The public URL should remain the same. Free hosting can sleep, restart and discard temporary files. Download results promptly; run links expire after one hour while server stays alive. Treat run URLs as private bearer links; don't post actual candidate files to public GitHub or public video. For the recording, redact identifying public-lead information or use sample files; share real lead exports only with authorized recipients. A production deployment needs authentication, retention controls, lawful processing and appropriate recruitment data access.

## Results
- `candidates_with_email.csv`: public leads with independently verified work emails (currently header-only; no enrichment integration).
- `candidates_without_email.csv`: public leads found, with unknown fields blank.
- `sample_candidates_with_email.csv`, `sample_candidates_without_email.csv`: separate fictional examples with and without synthetic emails.
- `public_candidate_evidence.json`: source links, evidence, search outcomes and scope; actual commute unknown.
- `matching_audit.json`: sample matching and simulated commute evidence.
- `vacancy.json`, `alternative_titles.txt`, `previous_employers.txt`, `previous_employers.json`, `skills_list.txt`, `linkedin_post.txt`, `banner_prompt.txt`, `run_report.json`, `results_readme.txt`.
- `all_results.zip`: all outputs from that one run.

## Acceptance tests before sending the link again
Run `python -m unittest discover -s tests -v` (offline automated tests). These use fixtures, not live provider responses. Then verify the deployed `/health`, run three unrelated current public job URLs from at least two platforms (including a Swiss vacancy), and try a title-only input. Check that each selected advert, role, skills, and draft changes correctly. Review actual search status, public source URLs and any missing evidence. An empty public file or blocked advert is not a successful real sourcing result. If there are no usable public leads, try another accessible advert; do not describe fictional records as real. Verify both real and sample CSV pairs, source evidence, skills and draft ZIP, and all eight step statuses. Record an actual end-to-end run with no intervention, using the sample data for the public video and sharing real lead results only privately as appropriate. Live integration has not been verified in the build environment. It needs operator testing before resubmission.
