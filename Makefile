.PHONY: test all search final samples
test:     ; python -m pytest -q
search:   ; python experiments/run_variant_search.py
final:    ; python experiments/run_final_selection.py
samples:  ; python experiments/build_crm_samples.py
all: test search final samples
