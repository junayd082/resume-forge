.PHONY: test all search final samples audit-eval audit-eval-live
test:     ; python -m pytest -q
search:   ; python experiments/run_variant_search.py
final:    ; python experiments/run_final_selection.py
samples:  ; python experiments/build_crm_samples.py
audit-eval:      ; python experiments/run_auditor_eval.py --provider baseline
audit-eval-live: ; python experiments/run_auditor_eval.py --provider anthropic
all: test search final samples audit-eval
