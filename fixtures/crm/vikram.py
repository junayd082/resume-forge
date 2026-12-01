"""Vikram's vault (built ONLY from interview answers, each fact tagged with its source answer) + CRM resume."""
import json
from resume_forge.render import build_docx, to_pdf, parse_check

# Each fact: id, source answer (round.question), and the resume wording. Wording may rephrase, never add.
FACTS = {
 "N1": ("R2.1-2", "Built Power BI dashboards tracking order status, shipment delays and customer account trends for managers and account teams, reducing recurring manual reporting effort by about 30%."),
 "N2": ("R2.3", "Wrote SQL Server queries (SELECT, JOINs, GROUP BY) to pull report data and investigate discrepancies between customer and order records across data sources."),
 "N3": ("R3.4", "Helped consolidate customer and order reporting from two internal systems and standardize shared customer and account reporting fields."),
 "N4": ("R2.4", "Maintained reporting documentation with field and metric definitions, and explained reports to managers and account managers when questions came up."),
 "M1": ("R1.3, R2.5", "Maintained Zoho CRM leads, contacts, accounts, deal stages and follow-ups for an 8-person sales team, and ran weekly pipeline and sales-activity reports."),
 "M2": ("R2.6", "Found about 140 duplicate or outdated CRM records by auditing Zoho exports in Excel, raising contact-record completeness from 76% to 91%."),
 "M3": ("R2.9, R1.11", "Gathered reporting needs from sales managers and reps, mapped them to available Zoho fields, and standardized weekly pipeline templates, cutting prep time from about 4 hours to 2.5 hours."),
 "M4": ("R2.8", "Recommended new Zoho views and filters for pipeline, deal-stage and sales-activity reporting based on sales team needs."),
 "M5": ("R2.10", "Showed colleagues how to use the new reporting templates."),
 "W1": ("R1.2, R2.12", "Handled inquiries, service requests, appointments, complaints and cancellations for about 1,200 active customer accounts in the company's customer management system."),
 "W2": ("R2.11", "Built an Excel follow-up tracker showing outstanding customer requests and callbacks, which helped reduce missed callbacks."),
 "W3": ("R1.4, R1.7", "Checked customer records for duplicate phone numbers and inconsistent emails, and trained 2 new hires on customer-record and service-request processes."),
}

resume = {
 "cfg": {"skills_first": True},
 "contact": {"name": "Vikram (test candidate)", "city": "Houston, TX", "phone": "(555) 010-0000", "email": "vikram@example.com", "linkedin": "linkedin.com/in/example"},
 "headline": "CRM & Sales Operations | Zoho CRM, Excel, SQL Server, Power BI",
 "summary": ("Sales and business operations professional with 5+ years of work involving customer data across customer support, "
             "sales operations and reporting roles. Kept Zoho CRM data accurate for an 8-person sales team, raising contact-record "
             "completeness from 76% to 91%, and builds Excel, SQL Server and Power BI reporting for managers. Microsoft Certified "
             "Power BI Data Analyst Associate; completed Salesforce Trailhead modules in Platform Basics, Data Modeling, and reports and dashboards."),
 "skills": {
   "CRM": ["Zoho CRM (leads, contacts, accounts, deal stages, pipeline reports)", "customer management systems", "Salesforce (Trailhead: Platform Basics, Data Modeling, reports & dashboards)"],
   "Excel": ["pivot tables", "VLOOKUP", "conditional formatting", "charts", "CRM export reconciliation"],
   "Data & BI": ["SQL Server (SELECT, JOINs, GROUP BY)", "Power BI"],
   "Practices": ["CRM data cleanup & deduplication", "translating reporting requests into reports", "reporting documentation", "user support"],
 },
 "experience": [
   {"title": "Reporting & Data Support Analyst", "company": "Northstar Distribution Services", "location": "Houston, TX", "start": "2025-01", "end": "2026-10",
    "bullets": [FACTS[k][1] for k in ["N1", "N3", "N2", "N4"]], "fact_ids": ["N1", "N3", "N2", "N4"]},
   {"title": "Sales Operations Coordinator", "company": "Meridian Office Solutions", "location": "Houston, TX", "start": "2022-09", "end": "2024-12",
    "bullets": [FACTS[k][1] for k in ["M1", "M2", "M3", "M4", "M5"]], "fact_ids": ["M1", "M2", "M3", "M4", "M5"]},
   {"title": "Operations & Customer Support Associate", "company": "Westbridge Home Services", "location": "Houston, TX", "start": "2021-02", "end": "2022-08",
    "bullets": [FACTS[k][1] for k in ["W1", "W2", "W3"]], "fact_ids": ["W1", "W2", "W3"]},
 ],
 "projects": [],
 "education": [{"degree": "B.B.A. in Information Systems", "school": "University of Houston–Downtown", "location": "Houston, TX", "end": "2020-12"}],
 "certs": ["Microsoft Certified: Power BI Data Analyst Associate (Mar 2025)", "Salesforce Trailhead: Platform Basics, Data Modeling, reports & dashboards"],
}

GAPS = [
 "R2 (required) Hands-on Salesforce: NOT met professionally. Only Trailhead practice. Closest real proof: Zoho CRM work. Do not claim Salesforce experience.",
 "R6 Imports / Data Loader: NOT met. No bulk imports (R2.7).",
 "P1 Salesforce Admin cert: NOT held.",
 "P2 Flow/automation: NOT met. No Flows, macros or workflows (R1.8).",
 "P3 Marketing automation: NOT met (R1.9).",
 "P5 Conversion/win-rate metrics: NOT owned (R2.8); pipeline and deal stages only.",
]

if __name__ == "__main__":
    p = "results/samples/Vikram_CRM_Analyst_Resume.docx"; build_docx(resume, p); pdf = to_pdf(p, "results/samples")
    chk, _ = parse_check(pdf, resume); print(chk)
