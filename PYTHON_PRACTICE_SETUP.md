# Python practice setup

Python lessons run only inside an isolated Docker container. Workbench does not execute learner code directly on your computer.

## Windows setup

1. Install Docker Desktop and start it.
2. Open PowerShell in the installed Workbench folder (the same folder that contains `Workbench.exe` and `Dockerfile.academy-python`).
3. Build the approved learning image:

```powershell
docker build -f Dockerfile.academy-python -t workspacegoks-academy-python:3.12 .
```

4. Wait until Docker reports a successful build.
5. Open Learning Academy → Python programming → **Check setup**.

The image includes pinned versions of NumPy, pandas, SciPy, Matplotlib and scikit-learn.

If Docker cannot connect to its engine, start or restart Docker Desktop. Do not remove the sandbox restrictions or run learner code directly on the host.
