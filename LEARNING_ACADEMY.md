# Learning Academy

## Purpose

Learn a Language is the structured learning area inside Goks. It teaches practical programming, mathematics, data science, machine learning and software engineering. The goal is to build skills a learner can demonstrate in real work and explain in interviews, not only teach someone to use AI tools.

## Teaching style

Every lesson should use:
1. A plain-English explanation.
2. Correct industry terms and their meanings.
3. A short code or worked example.
4. A practical task the learner must complete.
5. Questions an interviewer, teacher or teammate may ask.

Keep the real professional terms. Explain them simply instead of replacing them with vague words.

## Lesson depth layer

Every lesson also carries a structured depth layer in `static/learning-academy-depth.js`, keyed by course id and exact lesson title. Each entry contains:

- `deepDive`: two or more paragraphs that explain the concept, why it matters and how professionals use it.
- `steps`: a short ordered method for working through the topic.
- `examples`: two fully worked examples with code, expected output and an explanatory note.
- `pitfalls`: common mistakes and how to avoid them.
- `stretch`: a harder task with a hint and a worked solution.
- `interview`: interview questions with model answers.
- `walkthrough` (optional): a real, line-numbered screenshot captured from this repository, with the source file, line range and the points to notice.
- `figure` (optional): a real licensed photograph used to ground an abstract idea, with alt text, caption and credit.

The depth layer is rendered in the lesson panel, counted in the estimated read time, and included in the Markdown lesson notes and course packs. Code screenshots are generated from live source by `.github/scripts/capture_code_screenshots.py` and their provenance (source file, line range, dimensions) is recorded in `static/assets/academy/provenance.json`. Photographs are stored under `static/assets/design/` with licensing recorded in `static/assets/design/credits.json`. No lesson invents code or image data: screenshots come from the checked-out repository and photos are CC0, public-domain or CC-BY works with attribution.

## Starter course catalogue

- Python programming
- HTML
- CSS
- JavaScript
- Mathematics and Wolfram Language
- Data science with Python
- Machine learning foundations
- Professional developer skills: Git, APIs, testing, deployment and security basics

The initial catalogue is a foundation. Each course should grow into beginner, intermediate and advanced modules with reviewed lessons, exercises, projects and assessments.

## Current foundation

- Course and lesson content is bundled with the app so the catalogue does not need a live AI response or an internet connection to open.
- Learners can move between courses and lessons.
- Lesson completion is saved in local browser storage on that device.
- Lesson notes and complete course packs can be downloaded as Markdown files for offline reading.
- The mathematics course includes a downloadable starter formula sheet.
- The UI follows the app theme and has a compact mobile layout.
- AI should be optional help, not the source of truth for lesson content.

## Next implementation stages

1. Expand the lesson content and add quizzes, answer explanations, formula sheets, printable course notes and downloadable exercise packs.
2. Connect lessons to Code Workspace and the existing live preview.
3. Add safe code execution. Python must run in a restricted sandbox with resource limits; never execute learner code inside the main app process with unrestricted file, network or operating-system access.
4. Run HTML, CSS and JavaScript exercises in a separate sandboxed browser frame. Do not weaken the current preview frame's sandbox policy.
5. Add assessed projects, rubrics, portfolio evidence and progress reports.
6. Add advanced data science and ML topics: SQL, NumPy, pandas, visualisation, probability, statistics, linear algebra, model evaluation, deep learning, deployment and monitoring.
7. Add optional progress sync only after the app's account and sync design is clear. Keep local progress available offline.

## Learning quality

- Teach the concept before showing a tool command.
- Explain what the code does, not only what to copy.
- Use realistic but safe sample data.
- Include common mistakes and debugging tasks.
- Teach model limits, data quality, privacy, security and responsible use.
- Do not describe completion as an accredited qualification. Certificates, if added, must clearly be Goks course-completion records.


## Quality checks

The quality workflow checks the Learning Academy JavaScript syntax and runs the Python regression suite, including the Learning Academy structure checks.

## Interactive learning stage

The interactive practice stage adds:
- A small HTML/CSS/JavaScript editor with a preview inside an iframe sandboxed with scripts only and a restrictive Content Security Policy. It does not share the app's origin or storage.
- Short factual quizzes with answer checking for the main courses.
- Practical project briefs with locally saved completion checklists.
- More advanced data science lessons covering data quality, joins and aggregation, exploratory analysis, reproducibility, statistical inference, experiment design, time-series forecasting, privacy and fairness.

Python, SQL and notebook execution are not enabled in this stage. The app must not execute learner Python code in its main process. A later Python runner needs a separately deployed, resource-limited sandbox with no secrets, no network access, strict CPU/memory/time limits and a disposable filesystem. The current browser preview is for HTML/CSS/JavaScript only.

## Project assessments and quiz feedback

Quizzes now explain why an answer is correct and keep the learner's latest and best scores on the same device. Project briefs include skill criteria and a notes area so learners can record what they built and what they learned. This is a learning aid, not an accredited grading or certification system.

## SQL practice sandbox

The Academy includes a SQL course with a small fixed teaching dataset and a read-only query runner. Each request creates a fresh in-memory SQLite database; student SQL cannot access application files, workspace data, model credentials or user conversations. Only SELECT and read-only WITH queries are accepted. A SQLite authorizer blocks writes, schema changes, attachment, pragmas and unapproved functions. Queries are bounded by input size, execution time, column count and returned rows. This is a teaching console, not a general database console.

Python execution remains disabled until a separate operating-system/container sandbox with CPU, memory, time, filesystem and network limits can be shipped and tested on each supported platform. The main application process will not execute submitted Python code.


## Isolated Python practice (first implementation)

The Academy now includes a Python editor and a backend runner that refuses to execute code unless Docker is available and the approved lesson image is already installed. It never falls back to running learner code in the Goks process.

The container is disposable and runs without network access, host-directory mounts or write access to its root filesystem. It drops Linux capabilities, enables no-new-privileges, runs as an unprivileged user and has process, memory, CPU, file-size, output and time limits. The Python wrapper also blocks network, subprocess and operating-system process audit events.

For local testing, an administrator must install and start Docker, then install the approved Python lesson image before the runner becomes available. The image can be selected with `ACADEMY_PYTHON_IMAGE`; production deployments should set this to a reviewed immutable image digest and manage image updates deliberately. If Docker or the image is unavailable, the UI reports that execution is unavailable. It does not execute code unsafely as a fallback.

This is an initial isolated runner, not a claim that every Docker host configuration is safe. Production rollout still requires review of Docker daemon access, image provenance and digest pinning, Windows and Linux behaviour, container cleanup after timeouts, rate limits, and security testing with hostile code.


## Data science and machine-learning coding practice

The isolated Python practice area is available from the Python, Data Science and Machine Learning courses. Each course opens a small starter example and saves its draft on the current device. The approved lesson image includes NumPy, pandas, SciPy, Matplotlib (non-interactive Agg backend) and scikit-learn so learners can practise data analysis and model evaluation without installing packages during a lesson.

Build the image from the repository root:

```sh
docker build -f docker/academy-python/Dockerfile -t workspacegoks-academy-python:3.12 .
```

The application checks for this image and keeps execution disabled if it is missing. Production deployments should pin the base image and the final lesson image by reviewed immutable digest, update dependencies deliberately, and continue to review the Docker host and sandbox limits. The runner has no network access, so learner code cannot install packages while it runs.
