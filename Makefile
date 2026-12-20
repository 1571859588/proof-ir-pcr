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

symbolic-check:
	python3 scripts/run_symbolic_refinement_pipeline.py

moore-check:
	python3 scripts/check_moore_output.py \
		examples/rtl/pcr_projection_abstract.v pcr_projection_abstract bad

baseline-check:
	python3 scripts/run_baseline_comparison.py

.PHONY: test check lean-check symbolic-check moore-check baseline-check
