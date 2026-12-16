build:
        docker build -t linearrag .

run-indexing:
        docker run -d --name linearrag-indexing \
        --env-file .env \
        -v "$(CURDIR)/../../data:/app/data" \
        -v "$(CURDIR):/app" \
        linearrag my_run.py  --index

run-qa:
        docker run -d --name linearrag-qa \
        --env-file .env \
        -v "$(CURDIR)/../../data:/app/data" \
        -v "$(CURDIR):/app" \
        linearrag my_run.py --qa --questions wildgraphbench
