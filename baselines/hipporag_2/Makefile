build:
	docker build -t hipporag-wiki .

run-indexing:
	docker run -d --name hipporag-indexing \
	--env-file .env \
	-v "$(CURDIR)/../../data:/app/data" \
	-v "$(CURDIR)/outputs:/app/outputs" \
	-v "$(CURDIR)/src:/app/src" \
	hipporag-wiki src/main.py index

run-qa:
	docker run -d --name hipporag-qa \
	--env-file .env \
	-v "$(CURDIR)/../../data:/app/data" \
	-v "$(CURDIR)/outputs:/app/outputs" \
	-v "$(CURDIR)/src:/app/src" \
	hipporag-wiki src/main.py qa --dataset wildgraphbench
