# Example EASA AD PDFs

This directory contains sample EASA Airworthiness Directives for testing.

Download real EASA ADs from: https://ad.easa.europa.eu/

Place PDF files here and run:
```bash
ad-check --pdf examples/your-ad.pdf --type "A320-214" --msn 1234
```

## Sample test commands

```bash
# Simple MSN range check
ad-check --pdf examples/sample-ad-range.pdf --type "A320-214" --msn 1234 5678

# Should return INCONCLUSIVE (mod-dependent)
ad-check --pdf examples/sample-ad-mod.pdf --type "A320-214" --msn 1234
```
