.PHONY: lint test bench

lint:
	kujo check server.kujo
	node --check web/app.js

test:
	./spectre test

bench:
	./spectre bench
