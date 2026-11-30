# apps/

Each application built on the Gluon platform lives here as its own **independent
git repository** — `apps/gfood/`, `apps/ggrocery/`, etc. — pushed to its own GitHub remote
(`beckfordp/<name>`), with its own `/conductor`, user stories, ADRs and acceptance
suite.

gshop, the exemplar the platform was built with, stays part of the platform
(`frontends/gshop`, `services/`).

An application builds on gluon's services, tools, libraries and ways of working.
Reuse, not copies: a gluon service is used as it is where it fits; where it doesn't, the
app raises a change request in the gluon service's backlog and the service gains a
generic interface beside the one it has. Apps never copy a gluon service
(gfood's [README](https://github.com/beckfordp/gfood#reuse-not-copies)). An app's own
services, for what gluon has nothing like, are repos under `apps/<app>/services/`, one per
service.

This directory is **not** tracked by gluon's own git repo (see `.gitignore`), bar
this README. `bin/sandbox-export --app <app>` carries one app to a sandbox session of its
own, and `bin/sandbox-save` brings its commits back (`bin/lib/sandbox.py`).
