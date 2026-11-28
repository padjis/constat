#!/usr/bin/env bash
#
# Install Constat on Linux, into a virtual environment of its own.
#
# Needs: python3 (3.11 or newer) and git. Needs NOT: root, a network beyond
# PyPI for one package, an API key, or anything installed system-wide.
#
#   ./install.sh                 # .venv, with the MCP agent surface
#   ./install.sh --extras dev    # add the test dependencies
#   ./install.sh --help
#
# It installs nothing globally and never calls sudo. A tool that documents
# other people's repositories has no business modifying the machine it runs
# on, and `pip install --user` into a system Python is the kind of change
# nobody remembers making.
#
# **It cannot put `constat` on your PATH.** A script runs in a child shell, so
# nothing it does to PATH survives it — which is the single most common way to
# get `constat: command not found` after a successful install. So it prints the
# absolute path at the end and tells you how to activate, rather than pretending
# to have done it.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

VENV=".venv"
EXTRAS="mcp"
EDITABLE=1
MINOR_MINIMUM=11

usage() {
  cat <<'USAGE'
Install Constat into a virtual environment.

  ./install.sh [--venv PATH] [--extras LIST] [--no-editable]

  --venv PATH     where the environment goes (default: .venv)
  --extras LIST   comma-separated extras (default: mcp)
                    mcp  the agent surface, `constat mcp`
                    dev  pytest and pytest-xdist, to run the suite
                    ai   an Anthropic provider Constat calls itself; the only
                         thing here that costs money per run, and the evidence
                         pipeline never reaches it
                  --extras '' installs the package alone.
  --no-editable   install a copy instead of linking the working tree. Use this
                  when you want the install to stop tracking your edits.
  -h, --help      this.

Re-running is safe: an existing environment is reused and upgraded in place.
USAGE
}

while [ $# -gt 0 ]; do
  case "$1" in
    --venv) VENV="${2:?--venv needs a path}"; shift 2 ;;
    --extras) EXTRAS="${2-}"; shift 2 ;;
    --no-editable) EDITABLE=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "install.sh: unrecognised argument: $1" >&2
      echo "Run ./install.sh --help for the options." >&2
      exit 2
      ;;
  esac
done

fail() {
  echo "install.sh: $1" >&2
  exit 1
}

step() {
  printf '\n\033[1m── %s\033[0m\n' "$1"
}

# -- what has to be true before anything is written ---------------------------
#
# Each of these refuses with what to do about it rather than letting pip fail
# three screens later. They are checked before the environment is created, so
# a refusal leaves nothing behind.

step "Checking what is here"

[ -f "$HERE/pyproject.toml" ] || fail \
  "no pyproject.toml beside this script. Run it from a Constat checkout:
  git clone https://github.com/padjis/constat && cd constat && ./install.sh"

PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || fail \
  "$PYTHON not found. Install Python 3.$MINOR_MINIMUM or newer, or point this
  at an interpreter: PYTHON=/usr/bin/python3.12 ./install.sh"

VERSION="$("$PYTHON" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
MAJOR="${VERSION%%.*}"
MINOR="${VERSION##*.}"
if [ "$MAJOR" -lt 3 ] || { [ "$MAJOR" -eq 3 ] && [ "$MINOR" -lt "$MINOR_MINIMUM" ]; }; then
  fail "$PYTHON is $VERSION; Constat needs 3.$MINOR_MINIMUM or newer.
  Point this at a newer one: PYTHON=python3.12 ./install.sh"
fi
echo "   python:  $PYTHON ($VERSION)"

# Constat shells out to `git` rather than reimplementing it (D-002), so without
# a git binary the evidence pipeline cannot run at all. Checked here because
# the failure otherwise arrives at the first `repo add`, long after install.
command -v git >/dev/null 2>&1 || fail \
  "git not found. Constat reads repositories by shelling out to git, so it
  cannot do anything without one. Install git and run this again."
echo "   git:     $(git --version)"

case "$VENV" in
  /*) VENV_ABS="$VENV" ;;
  *)  VENV_ABS="$HERE/$VENV" ;;
esac

# -- the environment ----------------------------------------------------------

if [ -d "$VENV_ABS" ]; then
  step "Reusing the environment at $VENV_ABS"
  [ -x "$VENV_ABS/bin/python" ] || fail \
    "$VENV_ABS exists but has no bin/python. Remove it and run this again:
  rm -rf '$VENV_ABS' && ./install.sh"
else
  step "Creating an environment at $VENV_ABS"
  # `--upgrade-deps` is deliberately not used: it reaches the network to
  # upgrade pip before the install, which turns a working offline install into
  # a failure. pip from ensurepip is old but sufficient.
  "$PYTHON" -m venv "$VENV_ABS" || fail \
    "could not create a virtual environment. On Debian and Ubuntu the venv
  module ships separately: apt install python3-venv"
fi

VENV_PYTHON="$VENV_ABS/bin/python"

# -- the install --------------------------------------------------------------

if [ -n "$EXTRAS" ]; then
  TARGET="$HERE[$EXTRAS]"
  SHOWN=".[$EXTRAS]"
else
  TARGET="$HERE"
  SHOWN="."
fi

ARGS=(install --quiet --upgrade)
[ "$EDITABLE" -eq 1 ] && ARGS+=(--editable)

step "Installing $SHOWN"
echo "   one runtime dependency, pydantic, for the records Constat persists"
"$VENV_PYTHON" -m pip "${ARGS[@]}" "$TARGET" || fail \
  "pip install failed. The output above says why. Nothing was installed
  outside '$VENV_ABS'."

# -- verification -------------------------------------------------------------
#
# Running it, not trusting that pip exited zero. CON-46 was precisely this
# failure: the wheel was missing every subpackage while the editable install
# kept importing from the working tree, so the artefact was broken and the
# install looked fine.

step "Checking it runs"
"$VENV_ABS/bin/constat" --version || fail \
  "installed, but '$VENV_ABS/bin/constat --version' does not run. That is a
  broken install rather than a broken machine — please report it with the
  output above."

if [ -n "$EXTRAS" ] && [ "${EXTRAS#*mcp}" != "$EXTRAS" ]; then
  "$VENV_PYTHON" -c 'import mcp' 2>/dev/null \
    && echo "   mcp:     importable, so 'constat mcp' will start" \
    || echo "   mcp:     NOT importable — 'constat mcp' will refuse" >&2
fi

# -- what to do next ----------------------------------------------------------

cat <<NEXT

$(printf '\033[1mInstalled.\033[0m') Constat is at:

  $VENV_ABS/bin/constat

Nothing was added to your PATH — a script cannot change the shell that ran it.
Either activate the environment:

  source $VENV_ABS/bin/activate
  constat --version

or spell out the path. An MCP client config needs the absolute path above
anyway, because it has neither your PATH nor an activated environment.

Then:

  ./demo.sh          the whole loop against a throwaway repository, no key,
                     no network, and your own ~/.constat is never touched
  USAGE.md           the manual: how the evidence gets read, every exit code
  LIMITS.md          what Constat does not do and has not verified

Your workspace will live at ~/.constat, or wherever CONSTAT_HOME points.
NEXT
