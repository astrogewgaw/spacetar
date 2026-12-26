pkg  := "spacetar"

alias t := test
alias d := docs
alias c := clean
alias i := install
alias u := uninstall


# List available commands.
default:
  @just --choose


# Clean up.
@clean:
    echo "Cleaning..."
    rm -rf dist
    rm -rf build
    rm -f *.gif
    rm -rf .coverage
    rm -rf docs/build
    rm -rf .ruff_cache
    rm -rf .pytest_cache
    fd -I -e pyc -x rm -rf
    fd -I __pycache__ -x rm -rf

# Run tests.
@test: && clean
  pytest -vv tests

# Lint, check formatting, type-check and check docstring coverage.
@lint:
  ruff check .
  ruff format --check .
  pyright src
  interrogate src

# Run tests with a coverage report.
@cov: && clean
  pytest --cov --cov-report=term tests

# Rebuild src/spacetar/data/spacetar.db from the JSON files beside it.
@db:
  python -c "from spacetar.database import build; build()"

# See what is new in astromol, the Astrochymist and the catalogues.
@check:
  python tools/check.py

# Mark what `just check` shows as looked at.
@seen:
  python tools/check.py --seen

# Install.
@install: && clean
    echo "Installing..."
    pip install -e ".[dev]"

# Uninstall.
@uninstall: && clean
    echo "Uninstalling {{pkg}}..."
    pip uninstall {{pkg}}
    rm -rf build
    rm -rf src/{{pkg}}.egg-info
    rm -rf src/{{pkg}}/_version.py

# Build the docs into docs/build; warnings are errors.
@docs:
    sphinx-build -W --keep-going -b html docs/source docs/build

# Record the preview GIF, with vhs.
@gif:
    vhs tapes/spacetar.tape

# Take the screenshots in the README, with vhs.
@shots:
    vhs tapes/tables.tape
    vhs tapes/summaries.tape
