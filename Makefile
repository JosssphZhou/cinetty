# cinetty: terminal architecture animations from templates.
# Pick a template (make templates), fill a project.yaml, check it, play it in your terminal.

PY      := .venv/bin/python
INPUT   ?=
FORMAT  ?= text
AT      ?= 20
TEST_PATTERN ?= test*.py
LOOP    ?=
DURATION ?= 20
FPS      ?= 60
SIZE     ?= 1920x1080
SAMPLES  ?= 32
DEVICE   ?= auto

.PHONY: help setup setup-photo templates check play preview once trailer trailer-still trailer-techno test

help:
	@echo "make setup                       install light Python deps for text templates and checks"
	@echo "make setup-photo                 add photo deps and download the models into models/"
	@echo "make templates                   list templates (id, kind, purpose, terminal size, preview)"
	@echo "make check   INPUT=project.yaml  check a project against its template (FORMAT=json for agents)"
	@echo "make play    INPUT=project.yaml  play it in this terminal (LOOP=1 repeats it; Ctrl-C stops)"
	@echo "make once    INPUT=project.yaml  print one frame (AT=seconds)"
	@echo "make test                        run the tests (no terminal window needed)"
	@echo "make trailer INPUT=project.yaml  render a 3D MP4 (Blender 5, FFmpeg with libx264)"
	@echo "make trailer-still INPUT=project.yaml AT=10  render a PNG (time in the trailer)"
	@echo "make trailer-techno INPUT=project.yaml MASTER=out/trailer.mp4  cut a 15s stereo edit without Blender"
	@echo "Options: OUTPUT=path DURATION=20 FPS=60 SIZE=1920x1080 SAMPLES=32 DEVICE=auto"

setup:
	@bash scripts/setup.sh

setup-photo:
	@bash scripts/setup.sh --photo

templates:
	@$(PY) -m cinetty templates --format $(FORMAT)

check:
	@test -n "$(INPUT)" || { echo "usage: make check INPUT=path/to/project.yaml"; exit 2; }
	@$(PY) -m cinetty check "$(INPUT)" --format $(FORMAT)

play:
	@test -n "$(INPUT)" || { echo "usage: make play INPUT=path/to/project.yaml"; exit 2; }
	@bash scripts/play.sh "$(INPUT)" $(if $(LOOP),--loop)

# The older name of play.
preview: play

once:
	@test -n "$(INPUT)" || { echo "usage: make once INPUT=path/to/project.yaml AT=12"; exit 2; }
	@$(PY) -m cinetty once "$(INPUT)" --at $(AT)

trailer: OUTPUT ?= out/trailer.mp4
trailer-techno: OUTPUT ?= out/techno.mp4
trailer-still: OUTPUT ?= out/trailer.png
trailer-still: AT = 0
export INPUT OUTPUT DURATION FPS SIZE SAMPLES DEVICE AT MASTER
trailer trailer-still:
	@test -n "$$INPUT" || { echo "usage: make $@ INPUT=path/to/project.yaml"; exit 2; }
	@"$(PY)" -m cinetty trailer "$$INPUT" --duration "$$DURATION" --fps "$$FPS" --size "$$SIZE" \
		--samples "$$SAMPLES" --device "$$DEVICE" --output "$$OUTPUT" $(if $(filter trailer-still,$@),--still "$$AT")

trailer-techno:
	@test -n "$$INPUT" -a -n "$$MASTER" || { echo "usage: make $@ INPUT=project.yaml MASTER=out/trailer.mp4"; exit 2; }
	@"$(PY)" -m cinetty trailer-techno "$$INPUT" --master "$$MASTER" --output "$$OUTPUT"

test:
	@$(PY) -m unittest discover -s tests -p "$(TEST_PATTERN)"
