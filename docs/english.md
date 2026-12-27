# Genesis Research Lab

A local, project-based research workflow by [mulan2022](https://github.com/mulan2022). Define a research question, two complementary tracks and acceptance criteria in TOML. Run proposal review, concurrent investigation, independent critique, a lab meeting and a research brief. The dashboard and default prompts are in Chinese.

## Run an offline example

Use Python 3.11 or newer. From the source directory run

```sh
python -m pip install .
python -m genesis_lab init workspaces/demo --template forecast
python -m genesis_lab -p workspaces/demo run
python -m genesis_lab -p workspaces/demo serve
```

Visit [the local dashboard](http://127.0.0.1:18690/). The example computes real metrics over simulated data with a deterministic workflow. The corpus template uses invented letters and minutes. Neither template calls a model.

## Run a study

Create a new project with `python -m genesis_lab init workspaces/study`, edit all research fields in `lab.toml` and place permitted text inputs in `materials/`. For the Codex backend install and authenticate the Codex CLI separately, then run

```sh
python -m genesis_lab -p workspaces/study run --live
python -m genesis_lab -p workspaces/study serve --live
```

For simultaneous chat, start the server in a second terminal. Codex uses read-only mode by default. Add `--write` for execution and helper stages that need workspace writes. The optional command backend executes a trusted external program as your local user. Review [the execution boundaries](../SECURITY.md) first.

The Codex backend uses temporary sessions for research and chat replies. Each member can draw on their own project journal across rounds. Independent review sessions exclude prior journals. Click an avatar on the dashboard or in group chat to search entries by round or keyword. Anyone with dashboard access can read all journals.

A project stores its state under `.genesis/`. The latest research brief is `.genesis/latest.md`. Check source documents, results, negative evidence and citations before drawing conclusions or sharing the draft. MIT licensed. Developed with AI assistance.
