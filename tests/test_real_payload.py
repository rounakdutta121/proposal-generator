import requests, json, tempfile, os

BASE = "http://localhost:8000"

# Minimal valid PNG
MINI_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
    "+P+/HgAFhAJ/wN2Q3AAAAABJRU5ErkJggg=="
)

payload = {
    "client": {
        "name": "Rounak",
        "company": "Damnart",
        "website": "https://damnart.com",
        "industry": "digital marketing",
        "branding": {
            "logo_present": True,
            "brand_colors": ["#d32f2f", "#000000", "#ffffff"],
            "brand_voice": "Confident, direct, and slightly provocative"
        }
    },
    "proposal": {
        "project_overview": {
            "type": "Custom AI Chatbot Development",
            "description": "Development of a 24/7 AI-powered chatbot tailored for Panelverse to enhance customer service and boost revenue generation through effective automation and engagement.",
            "timeline": "June 4 - June 6, 2026",
            "budget": "$200"
        },
        "client_goals": [
            "Build a properly functioning AI chatbot aligned with business objectives.",
            "Increase revenue generation through improved and consistent customer interactions.",
            "Provide round-the-clock customer support to enhance satisfaction and loyalty."
        ],
        "recommended_solution": {
            "overview": "We propose delivering a Minimum Viable Product (MVP) AI chatbot integrating essential Natural Language Processing (NLP) capabilities to ensure responsive, accurate, and engaging customer communication. This chatbot will operate 24/7, providing immediate support and driving user engagement.",
            "key_features": [
                "Natural Language Processing (NLP) for intuitive user conversations.",
                "Basic analytics dashboard to monitor customer interactions and engagement.",
                "Escalation mechanism for complex queries routed to human agents.",
                "Customizable responses tailored to user behavior and history."
            ],
            "technical_requirements": [
                "Cloud-based hosting solution ensuring scalability and reliability within budget constraints.",
                "APIs enabling integration with Panelverse's existing platforms.",
                "Robust data privacy and security measures to protect customer data."
            ],
            "implementation_strategy": "Using a Lean Agile methodology, we will focus on rapid iterations over the 3-day timeline toward delivering core functionality within the allocated budget, paving the way for future expansions."
        },
        "project_deliverables": [
            "Basic AI chatbot with essential NLP features ready for initial deployment.",
            "Initial integration setup facilitating data exchange with existing systems.",
            "MVP hosted on a cost-effective cloud infrastructure.",
            "Pre-launch quality assurance ensuring reliability and usability."
        ],
        "timeline": [
            {
                "phase": "Phase 1: Requirements Gathering and Planning",
                "date": "June 4, 2026",
                "resource_allocation": {"Project Manager": 8}
            },
            {
                "phase": "Phase 2: Design and Development",
                "date": "June 5, 2026",
                "resource_allocation": {"AI Developer": 16}
            },
            {
                "phase": "Phase 3: Testing and Quality Assurance",
                "date": "June 6, 2026",
                "resource_allocation": {"Quality Assurance Tester": 8}
            },
            {
                "phase": "Phase 4: Lightweight Deployment",
                "date": "Immediately Post-Project",
                "resource_allocation": {"DevOps Engineer": 4}
            }
        ],
        "budget": {
            "total_budget": "$200",
            "alignment": "Scope is optimized to deliver a cost-effective MVP focusing on critical features to maximize value within budget.",
            "cost_optimization_methods": [
                "Leveraging open-source AI development tools.",
                "Utilizing cloud hosting with free or low-cost tiers.",
                "Streamlining workforce hours targeting essential tasks."
            ],
            "pricing_model": "Custom pricing aligned with deliverables and strict timeline adherence."
        },
        "risks": [
            {
                "risk": "Potential technical challenges causing delays.",
                "mitigation": "Regular progress updates and active issue resolution."
            },
            {
                "risk": "Budget constraints limiting feature scope.",
                "mitigation": "Phased deliveries with clear MVP focus and future upgrade paths."
            },
            {
                "risk": "Resistance to adoption or low user engagement.",
                "mitigation": "User education initiatives and marketing support."
            },
            {
                "risk": "Data privacy and security concerns.",
                "mitigation": "Strict compliance with data protection regulations from project inception."
            }
        ],
        "success_metrics": [
            "Increased customer engagement rates demonstrated via analytics.",
            "Higher customer satisfaction measured through feedback and surveys.",
            "Revenue growth linked to improved customer service experience."
        ],
        "business_benefits": [
            "Reduced response times accelerate customer support efficiency.",
            "Improved customer satisfaction fosters loyalty and repeat business.",
            "Enhanced conversion rates driven by proactive chatbot engagement.",
            "Scalability of support without incremental manpower costs."
        ],
        "future_upgrade_opportunities": [
            "Advanced NLP features enabling richer interactions.",
            "Comprehensive integration with CRM and other platforms.",
            "24/7 dedicated support and monitoring services.",
            "Robust analytics and user behavior insights dashboards.",
            "Additional capabilities such as multilingual support and lead tracking.",
            "Training packages for staff to effectively manage chatbot operations."
        ]
    },
    "assets": {
        "has_logo": True,
        "logo_filename": "",
        "logo_mimetype": "",
        "logo_base64": f"data:image/png;base64,{MINI_PNG}",
        "logo_attached": True
    }
}

# Generate
resp = requests.post(f"{BASE}/generate-proposal-pdf", json=payload, timeout=60)
print(f"Status: {resp.status_code}")
data = resp.json()
print(f"Response: {json.dumps(data, indent=2)}")

# Download
print(f"Downloading from: {BASE}{data['url']}")
dl = requests.get(f"{BASE}{data['url']}", timeout=30)
print(f"Download status: {dl.status_code}")
print(f"Content-Type: {dl.headers.get('content-type')}")
print(f"Content length: {len(dl.content)}")
out = os.path.join(tempfile.gettempdir(), "damnart_proposal.pdf")
with open(out, "wb") as f:
    f.write(dl.content)
print(f"PDF saved: {out} ({len(dl.content)} bytes)")
