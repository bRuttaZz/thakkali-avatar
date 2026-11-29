# Everything runs in docker; nothing is installed on the host.
IMAGE  := thakkali-avatar-dev
NAME   := thakkali-avatar
PORT   ?= 5055
RUN    := docker run --rm -u $(shell id -u):$(shell id -g) -v $(CURDIR):/work -e HOME=/tmp --memory 512m
X11    := $(if $(DISPLAY),-e DISPLAY=$(DISPLAY) -v /tmp/.X11-unix:/tmp/.X11-unix) \
          $(if $(XAUTHORITY),-e XAUTHORITY=/tmp/.Xauthority -v $(XAUTHORITY):/tmp/.Xauthority:ro)
SERVICE := $(RUN) -d --name $(NAME) -p $(PORT):5055 $(X11) $(IMAGE)

.PHONY: help build run headless viewer stop logs status demo check snapshot preview logo out clean

help:            ## list targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

build:           ## build the dev image
	docker build -q -t $(IMAGE) -f docker/Dockerfile docker

run: build       ## start the service with the demo window (X11/XWayland)
	$(SERVICE) python -m avatar
	@echo "api on http://localhost:$(PORT)  (make logs / make demo / make stop)"

headless: build  ## start the service without a window
	$(SERVICE) python -m avatar --no-window
	@echo "api on http://localhost:$(PORT)"

viewer:          ## open another viewer process attached to the running service
	docker exec -e DISPLAY=$(DISPLAY) $(NAME) python -m avatar.viewer

stop:            ## stop the service
	-docker stop $(NAME)

logs:            ## follow service logs
	docker logs -f $(NAME)

status:          ## print the service status
	docker exec $(NAME) curl -s localhost:5055/status; echo

demo:            ## play a scripted interaction against the running service
	docker exec $(NAME) sh tools/demo.sh

check:           ## run every curl example in docs/curl.md against the running service
	docker exec $(NAME) python tools/check_curl_doc.py

snapshot:        ## save the current frame to out/snapshot.png
	docker exec $(NAME) python tools/snapshot.py out/snapshot.png

preview: build   ## render poses, screens and gifs into out/
	$(RUN) $(IMAGE) python tools/preview.py

logo: build      ## render assets/logo-*.png
	$(RUN) $(IMAGE) python tools/logo.py

out: preview logo ## regenerate everything generated

clean:           ## remove generated previews and caches
	rm -rf out __pycache__ */__pycache__
