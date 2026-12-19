test:
	python3 -m unittest discover -s tests -v

check:
	@for file in examples/*.json; do \
		echo "=== $$file ==="; \
		PYTHONPATH=src python3 -m pcr_kernel.cli "$$file"; \
	done

lean-check:
	docker run --rm --entrypoint /bin/bash \
		-v "$$(pwd):/work" -w /work leanprovercommunity/lean:latest \
		-lc 'lean lean/PCRCore.lean'

.PHONY: test check lean-check
