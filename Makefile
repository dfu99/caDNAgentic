# cadnagentic — two cadences: iterate against LIVE code (make dev), ship occasionally (make release).
#
#   make dev      editable install — edits take effect instantly, NO rebuilds while you work
#   make release  build the frozen binary, SMOKE-TEST the real artifact, then install (aborts on fail)
#   make build / make smoke / make install   the release steps, individually
#   make version  print which build the installed cadnagentic reports
#
# The golden rule: rebuild only to SHIP. Never recompile just to test a change — that's what dev is for.

PY ?= python3

.PHONY: help dev build smoke install release version clean

help:
	@echo "make dev      — editable install (live code; no rebuilds while iterating)"
	@echo "make release  — build the frozen binary, smoke-test it, then install (aborts if smoke fails)"
	@echo "make build    — build dist/cadnagentic only"
	@echo "make smoke     — smoke-test dist/cadnagentic (version + native build + fidelity + chat box)"
	@echo "make install  — install dist/cadnagentic to ~/.local/bin (macOS-safe)"
	@echo "make version  — what the cadnagentic on your PATH reports"

dev:
	$(PY) -m pip install -e .
	@bash packaging/check_shadow.sh $(PY)

build:
	bash packaging/build_standalone.sh

smoke:
	$(PY) packaging/smoke_test.py dist/cadnagentic

install:
	bash packaging/install.sh

# build -> smoke -> install, in order; make stops before install if the smoke test exits non-zero,
# so a broken or feature-missing build can never silently ship.
release: build smoke install
	@echo ""
	@echo "released: $$(cadnagentic --version 2>/dev/null || echo '(run: cadnagentic --version)')"

version:
	@cadnagentic --version 2>/dev/null || echo "no cadnagentic on PATH (make dev, or make release)"

clean:
	rm -rf dist build_standalone caddna_harness/_buildinfo.py
