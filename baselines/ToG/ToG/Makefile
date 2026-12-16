build:
	docker build -t tog-eval .

run:
	docker run -d --name tog-eval \
	--env-file .env \
	-v $(CURDIR)/../data:/app/data \
	-v $(CURDIR)/src:/app/src \
	tog-eval src/my_run.sh