"""What field a role is in, for a visitor who is not the person this was built for.

The match is a keyword search over the job title: the longest matching keyword
wins, so "technical support" beats a bare "support". It is a best guess, not a
reading of the ad. A title that does not name its field lands in "other", and
plenty of real titles will land in the wrong field; the page and the README say
so rather than pretending otherwise.
"""

OTHER = "other"

# Used when config.json has no fields block of its own.
DEFAULTS = [
    {"id": "it", "label": "IT & software", "keywords": [
        "it support", "technical support", "it specialist", "it officer", "it engineer",
        "it administrator", "it technician", "information technology", "helpdesk",
        "help desk", "service desk", "desktop support", "network administrator",
        "network engineer", "system administrator", "sysadmin", "infrastructure",
        "cybersecurity", "security operations", "devops", "software engineer",
        "software developer", "web developer", "mobile developer", "full stack",
        "frontend", "backend", "application support", "erp", "odoo", "programmer",
    ]},
    {"id": "data", "label": "Data & analytics", "keywords": [
        "data entry", "data analyst", "data analysis", "data analytics", "data quality",
        "data collection", "data specialist", "business intelligence", "power bi", "sql",
        "database", "reporting analyst", "statistician", "analytics",
    ]},
    {"id": "engineering", "label": "Engineering", "keywords": [
        "civil engineer", "mechanical engineer", "electrical engineer", "site engineer",
        "planning engineer", "qc engineer", "qa engineer", "maintenance engineer",
        "structural engineer", "instrumentation", "hse", "safety engineer",
        "project engineer", "design engineer", "draftsman", "autocad", "surveyor",
        "telecom engineer", "engineer",
    ]},
    {"id": "manufacturing", "label": "Manufacturing & quality", "keywords": [
        "production", "operator", "technician", "quality control", "quality assurance",
        "welding", "machine", "factory", "assembly", "shift leader", "foreman", "cnc",
        "boilers", "utilities", "quality inspection", "quality engineer", "qc inspector",
        "steel", "metal",
    ]},
    {"id": "sales", "label": "Sales & business development", "keywords": [
        "sales", "business development", "account manager", "key account", "telesales",
        "showroom", "branch manager", "area manager", "sales representative",
    ]},
    {"id": "marketing", "label": "Marketing & content", "keywords": [
        "marketing", "social media", "seo", "content creator", "content writer", "brand",
        "media buyer", "copywriter", "community manager", "e-commerce", "ecommerce",
    ]},
    {"id": "design", "label": "Design & creative", "keywords": [
        "graphic designer", "graphic design", "ui designer", "ux designer", "ui/ux",
        "video editor", "motion graphics", "photographer", "art director",
        "illustrator", "designer",
    ]},
    {"id": "customer", "label": "Customer service", "keywords": [
        "customer service", "customer support", "call center", "contact center",
        "customer care", "client service", "complaints",
    ]},
    {"id": "finance", "label": "Accounting & finance", "keywords": [
        "accountant", "accounting", "finance", "financial", "auditor", "audit",
        "payable", "receivable", "treasury", "costing", "tax", "bookkeeper", "credit",
        "collection", "budgeting",
    ]},
    {"id": "admin", "label": "Admin & office", "keywords": [
        "administrative", "admin", "secretary", "receptionist", "office manager",
        "document controller", "clerk", "personal assistant", "executive assistant",
    ]},
    {"id": "hr", "label": "HR & recruitment", "keywords": [
        "human resources", "recruitment", "recruiter", "talent acquisition", "payroll",
        "personnel", " hr", "hr ",
    ]},
    {"id": "logistics", "label": "Logistics & supply chain", "keywords": [
        "logistics", "supply chain", "warehouse", "procurement", "purchasing", "import",
        "export", "customs", "storekeeper", "inventory", "fleet", "shipping", "freight",
        "distribution", "dispatcher", "driver", "delivery",
    ]},
    {"id": "healthcare", "label": "Healthcare", "keywords": [
        "nurse", "physician", "pharmacist", "pharmacy", "medical representative",
        "medical rep", "clinic", "dentist", "laboratory", "lab technician",
        "physiotherapist", "healthcare", "hospital", "doctor",
    ]},
    {"id": "education", "label": "Teaching & training", "keywords": [
        "teacher", "instructor", "tutor", "trainer", "education", "school",
        "kindergarten", "professor", "lecturer", "teaching assistant", "curriculum",
    ]},
    {"id": "hospitality", "label": "Hospitality & tourism", "keywords": [
        "hotel", "waiter", "waitress", "chef", "kitchen", "housekeeping", "tour guide",
        "travel agent", "reservation", "front desk", "concierge", "barista", "tourism",
        "restaurant", "hotel receptionist", "guest relations",
    ]},
    {"id": "legal", "label": "Legal", "keywords": [
        "lawyer", "legal", "counsel", "attorney", "paralegal", "contracts",
    ]},
    {"id": "translation", "label": "Translation & languages", "keywords": [
        "translator", "interpreter", "translation", "localization", "subtitling",
    ]},
    {"id": OTHER, "label": "Other roles", "keywords": []},
]


def classify(title, fields=None):
    """Return the field id for a job title.

    Each keyword that appears in the title adds its own length to that field's
    score, so a specific phrase ("technical support") outranks a generic word
    ("support"), and the highest total wins. Ties go to the earlier field.
    """
    text = (title or "").lower()
    best = OTHER
    best_score = 0
    for field in fields or DEFAULTS:
        score = 0
        for keyword in field.get("keywords", []):
            if keyword in text:
                score += len(keyword)
        if score > best_score:
            best = field.get("id") or OTHER
            best_score = score
    return best


def labels(fields=None):
    """Field id -> label, in the order config lists them."""
    return {field.get("id"): field.get("label") for field in (fields or DEFAULTS)}
