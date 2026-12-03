# Git

Git is a distributed version control system. It records every change made
to a project as a commit, so you can see the history of a file, undo a
mistake, and work on a feature in a separate branch without disturbing the
main code. Git is the standard tool for collaboration in software teams.

A typical Git workflow is: clone a repository, create a branch for your
change, commit small logical steps with clear messages, push the branch,
and open a pull request for review. Git stores the full history locally,
so most Git commands — log, diff, checkout — work offline. Remote hosting
services such as GitHub add pull requests, issues, and code review on top
of Git.

Git branches are cheap, which encourages short-lived feature branches.
Merging a branch back into main combines the histories; when two people
change the same lines, Git reports a merge conflict that a human must
resolve. Good Git habits — small commits, clear messages, pulling before
pushing — prevent most conflicts before they happen.
