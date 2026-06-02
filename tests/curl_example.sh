#!/usr/bin/env bash
# Example curl commands for testing the PDF generation API.
# The API now returns JSON with a download URL; use that URL to get the PDF.

BASE="http://localhost:8000"

# 1. Health check
curl -s "$BASE/health" | python -m json.tool

# 2. Generate proposal PDF (returns JSON with url)
echo "--- Generating PDF ---"
RESP=$(curl -s -X POST "$BASE/generate-proposal-pdf" \
  -H "Content-Type: application/json" \
  -d @- <<'JSON')
{
  "proposal": {
    "company_name": "TechCorp Solutions",
    "website": "https://techcorp.example.com",
    "industry": "Enterprise Software",
    "executive_summary": "A comprehensive digital transformation strategy.",
    "project_scope": [
      "Cloud migration",
      "Microservices architecture",
      "CI/CD pipeline setup"
    ],
    "risk_management": {
      "data_privacy": "GDPR and SOC 2 compliance.",
      "budget_overrun": "Weekly reviews with contingency fund."
    }
  },
  "assets": {}
}
JSON

echo "$RESP" | python -m json.tool

# 3. Extract the URL and download the PDF
URL=$(echo "$RESP" | python -c "import sys,json; print(json.load(sys.stdin)['url'])")
echo "--- Downloading PDF from $URL ---"
curl -s "$BASE$URL" -o test.pdf
echo "PDF saved to test.pdf ($(wc -c < test.pdf) bytes)"
