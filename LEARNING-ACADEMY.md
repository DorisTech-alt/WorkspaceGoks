# Goks Learning Academy

The Learning Academy is a structured learning area inside Goks. It is designed to teach practical skills in simple English while also teaching the correct terms used in software and data jobs.

## Learning rules

- Teach the idea in plain English first, then introduce its industry term.
- Include a real-work example and a short knowledge check in lessons.
- Learners must practise and explain their own work; AI is an optional helper, not a replacement for learning.
- Save lesson progress and the selected theme on the learner's device.
- Keep course material available locally; future content packs can add more lessons without changing the learning interface.
- Completion in Goks is a learning record, not an accredited qualification.

## Course paths

1. **Programming:** Python first, then HTML, CSS and JavaScript, followed by more languages and software engineering.
2. **Mathematics:** algebra, functions, graphs, linear algebra, calculus, probability, statistics and Wolfram Language.
3. **Data science:** data questions, data quality, Python, Pandas, SQL, visualisation, statistics and projects.
4. **Machine learning:** features, labels, training and test data, regression, classification, model evaluation and later deep learning.
5. **Professional engineering:** Git, APIs, databases, testing, security, deployment, cloud systems and system design.
6. **Advanced practice:** statistical modelling, deep learning, data engineering, MLOps and production systems.

## Safe execution roadmap

The first course release teaches concepts and code reading. It does not execute learner-submitted code. Before adding an in-app runner:

- Python exercises must run in a restricted sandbox with time, memory and filesystem limits.
- HTML/CSS/JavaScript previews must use a sandboxed iframe with a restrictive Content Security Policy.
- Never execute untrusted learner code in the main Goks server process.
- Keep network access disabled by default for beginner exercises.

## Next course-content milestones

- Expand each path into complete beginner, intermediate and advanced modules.
- Add guided exercises with expected results and automated checks.
- Add practical projects, downloadable notes and formula sheets.
- Add Wolfram Language practice and verified mathematics examples.
- Add data-science projects using clean, clearly licensed sample datasets.
- Add job interview questions with plain-English explanations and sample answer structures.
- Connect lesson code to the existing Visual Studio workspace after safe runner and editor handoff tests exist.
