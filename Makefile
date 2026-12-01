# Everything runs through uv; deps live in .venv, caches in .cache.
export UV_CACHE_DIR := $(CURDIR)/.cache/uv
PORT   ?= 5055
PY     := uv run python
URL    := http://localhost:$(PORT)

.PHONY: help sync run headless viewer status demo check snapshot preview logo out clean

help:            ## list targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

sync:            ## create/update .venv from uv.lock
	uv sync

run:             ## run the service with the demo window (Ctrl-C to stop)
	$(PY) -m avatar --port $(PORT)

headless:        ## run the service without a window (Ctrl-C to stop)
	$(PY) -m avatar --no-window --port $(PORT)

viewer:          ## open another viewer attached to the running service
	$(PY) -m avatar.viewer

status:          ## print the service status
	@curl -s -H "Authorization: Bearer $$THAKKALI_SECRET" $(URL)/status; echo

demo:            ## play a scripted interaction against the running service
	URL=$(URL) sh tools/demo.sh

check:           ## run every curl example in docs/curl.md against the running service
	$(PY) tools/check_curl_doc.py

snapshot:        ## save the current frame to out/snapshot.png
	$(PY) tools/snapshot.py out/snapshot.png

preview:         ## render poses, screens and gifs into out/
	$(PY) tools/preview.py

logo:            ## render assets/logo-*.png
	$(PY) tools/logo.py

out: preview logo ## regenerate everything generated

clean:           ## remove generated previews and caches
	rm -rf out .venv __pycache__ */__pycache__
