"""
Usage:
  1. Start the server:  uvicorn app.main:app --reload
  2. Run this script:   python tests/test_api.py
"""

import requests
import tempfile
import os

BASE_URL = "http://localhost:8000"

MINIMAL_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
    "+P+/HgAFhAJ/wN2Q3AAAAABJRU5ErkJggg=="
)

SAMPLE_PAYLOAD = {
    "proposal": {
        "company_name": "TechCorp Solutions",
        "website": "https://techcorp.example.com",
        "industry": "Enterprise Software",
        "title": "Digital Transformation Proposal",
        "executive_summary": (
            "This proposal outlines a comprehensive digital transformation "
            "strategy for modernizing business operations across the organization."
        ),
        "project_scope": [
            "Cloud infrastructure migration",
            "Microservices architecture implementation",
            "CI/CD pipeline setup and automation",
            "Security audit and compliance certification",
        ],
        "timeline": {
            "phase_1": "Months 1-3: Discovery, requirements gathering, and planning",
            "phase_2": "Months 4-8: Core implementation and development",
            "phase_3": "Months 9-10: Testing, QA, and user acceptance",
            "phase_4": "Months 11-12: Deployment and handover",
        },
        "risk_management": {
            "data_privacy": "Strict compliance with GDPR and SOC 2 standards from day one.",
            "budget_overrun": "Weekly budget reviews with a 10% contingency fund allocated.",
            "scope_creep": "Formal change request process required for any scope adjustments.",
        },
        "success_metrics": [
            "Increased customer engagement rates demonstrated via analytics.",
            "Higher customer satisfaction measured through feedback and surveys.",
            "Revenue growth directly linked to improved customer service experience.",
        ],
        "business_benefits": [
            "Reduced response times accelerating customer support efficiency.",
            "Improved customer satisfaction fostering loyalty and repeat business.",
            "Enhanced conversion rates driven by proactive engagement.",
            "Scalable support without incremental manpower costs.",
        ],
        "future_upgrade_opportunities": [
            "Advanced NLP features enabling richer interactions.",
            "Comprehensive integration with CRM and other platforms.",
            "24/7 dedicated support and monitoring services.",
            "Robust analytics and user behavior insights dashboards.",
            "Additional capabilities such as multilingual support and lead tracking.",
            "Training packages for staff to effectively manage operations.",
        ],
    },
    "assets": {
        "logo_base64": f"data:image/png;base64,{MINIMAL_PNG_BASE64}",
        "logo_filename": "logo.png",
    },
}


def test_generate_pdf():
    # generate returns JSON with a download URL
    resp = requests.post(f"{BASE_URL}/generate-proposal-pdf", json=SAMPLE_PAYLOAD, timeout=60)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text[:200]}"

    data = resp.json()
    assert "url" in data, f"Response missing 'url' key: {data}"
    assert "size_bytes" in data, f"Response missing 'size_bytes' key: {data}"
    assert "filename" in data, f"Response missing 'filename' key: {data}"
    assert data["filename"] == "proposal.pdf"
    assert data["size_bytes"] > 0

    print(f"OK - Generate response: url={data['url']}, size={data['size_bytes']}")

    # download the PDF from the URL
    dl_resp = requests.get(f"{BASE_URL}{data['url']}", timeout=30)
    assert dl_resp.status_code == 200, f"Download failed: {dl_resp.status_code} {dl_resp.text[:200]}"
    assert dl_resp.headers.get("content-type") == "application/pdf", (
        f"Unexpected content-type: {dl_resp.headers.get('content-type')}"
    )

    out = os.path.join(tempfile.gettempdir(), f"test_proposal_{os.urandom(4).hex()}.pdf")
    with open(out, "wb") as f:
        f.write(dl_resp.content)

    print(f"OK - PDF downloaded: {len(dl_resp.content)} bytes -> {out}")


def test_health():
    resp = requests.get(f"{BASE_URL}/health", timeout=30)
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    print("OK - Health check")


def test_missing_logo():
    payload = {
        "proposal": {
            "company_name": "No Logo Inc.",
            "industry": "Consulting",
            "description": "This proposal has no logo - should render gracefully.",
        },
        "assets": {},
    }
    resp = requests.post(f"{BASE_URL}/generate-proposal-pdf", json=payload, timeout=60)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert "url" in data
    print(f"OK - Missing logo handled: url={data['url']}, size={data['size_bytes']}")


def test_deeply_nested():
    payload = {
        "proposal": {
            "company_name": "Deep Corp",
            "nested_section": {
                "level_one": {
                    "level_two": {
                        "level_three": {
                            "final_detail": "This content is deeply nested and should render safely."
                        }
                    }
                }
            },
        },
        "assets": {},
    }
    resp = requests.post(f"{BASE_URL}/generate-proposal-pdf", json=payload, timeout=60)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert "url" in data
    print(f"OK - Deeply nested: url={data['url']}, size={data['size_bytes']}")


def test_no_assets_key():
    payload = {"proposal": {"company_name": "Minimal Co", "note": "No assets key at all."}}
    resp = requests.post(f"{BASE_URL}/generate-proposal-pdf", json=payload, timeout=60)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert "url" in data
    print(f"OK - No assets key: url={data['url']}, size={data['size_bytes']}")


if __name__ == "__main__":
    test_health()
    test_generate_pdf()
    test_missing_logo()
    test_deeply_nested()
    test_no_assets_key()
    print("\nAll tests passed.")
