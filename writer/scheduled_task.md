# Prompt for the weekly Claude scheduled task (writer, option A)

Clone the GitHub repository storiesintown-cpu/Storiesintown (push access). Then:

1. Run `python -m pipeline.writer --brief 7` and read the output: it lists the ids and number of parts of the next 7 stories (pattern after the pilot: 3-3-2-4-1-3-5-1-2 parts, then again) and the rules already used.
2. Read `writer/prompt.md` and write those 7 stories, one JSON file each in `data/stories/<id>.json`, following every rule in it. Make each story genuinely different from the used rules and from each other.
3. Run `python -m pipeline.validate`. Fix every FAIL and run it again until all files are OK.
4. Run `python -m pipeline.writer --commit-plan 7`.
5. Commit with the message "stories: add <first id>-<last id>" and push to the main branch. If the push is rejected, pull with rebase and push again.
6. Reply with a one-line summary per story: id, parts, rule.
