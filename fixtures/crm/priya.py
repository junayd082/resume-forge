from resume_forge.render import build_docx, to_pdf, parse_check
B = {
 "B1": "Identified duplicate contacts in a ~1,200-record client database by matching emails and normalized phone numbers in Excel, and coordinated the cleanup that cut duplicates by about 65%.",
 "B2": "Flagged incomplete contact records and worked with account managers to correct them, helping raise contact-data completeness from about 78% to 93% across two client accounts.",
 "B3": "Built standardized Excel templates (PivotTables, XLOOKUP, SUMIFS) for weekly client campaign performance reports, cutting report prep time by about 30%.",
 "B4": "Reconciled HubSpot lists against Salesforce contact exports to find missing or mismatched records, and wrote the pre-upload checking instructions the team used for campaign lists.",
 "B5": "Ran and filtered existing Salesforce reports on Contacts, Leads, Accounts and Campaigns by lead source, campaign and status, and reviewed HubSpot engagement and conversion data.",
 "B6": "Built a spreadsheet tracker flagging leads without documented follow-up and routed them to account managers.",
 "B7": "Clarified report needs with account managers (campaign, time period, customer group) before building each request, and checked contact lists for missing email, phone and company data.",
 "M1": "Made aging open cases easier to spot and helped the team follow up on them, helping cut unresolved cases older than seven days by about 22%.",
 "M2": "Helped introduce a customer-information verification checklist for the customer service team to reduce missing contact details.",
 "M3": "Onboarded 4 new employees on updating customer records, documenting interactions and verification procedures; worked with scheduling and billing to resolve customer issues.",
 "C1": "Suggested a pre-submission review checklist after spotting incomplete documentation behind returned requests, helping reduce returned account maintenance requests by about 15%.",
 "C2": "Maintained about 98.5% accuracy in internal quality reviews while processing account maintenance requests and preparing daily transaction and exception summaries.",
}
r = {"cfg": {"skills_first": True},
 "contact": {"name": "Priya (test candidate)", "city": "Houston, TX", "phone": "(555) 010-0001", "email": "priya@example.com", "linkedin": "linkedin.com/in/example"},
 "headline": "CRM & Customer Data | Salesforce, HubSpot, Excel",
 "summary": "Marketing and customer operations professional with 5+ years working with customer and contact data across marketing, customer experience and banking operations. Uses Salesforce and HubSpot in client work, helped raise contact-data completeness from 78% to 93%, and builds Excel reporting templates and data-quality checklists that teams use. HubSpot Email Marketing certified; completed Salesforce Trailhead CRM Basics and Reports & Dashboards.",
 "skills": {"CRM & Marketing": ["Salesforce (Contacts, Leads, Accounts, Campaigns; reports and filters)", "HubSpot (contact lists, campaign and engagement reporting)"],
            "Excel": ["PivotTables", "XLOOKUP", "SUMIFS", "reporting templates", "Google Sheets"],
            "Data quality": ["duplicate matching", "completeness checks", "list reconciliation"],
            "Process": ["checklists & documentation", "onboarding new staff", "cross-team issue resolution"]},
 "experience": [
  {"title": "Marketing Campaign Coordinator", "company": "Bluehaven Digital Group", "location": "Houston, TX", "start": "2024-03", "end": "present", "bullets": [B[k] for k in ["B1","B2","B7","B4","B3","B5","B6"]]},
  {"title": "Customer Experience Specialist", "company": "Meridian Home Services", "location": "Sugar Land, TX", "start": "2022-06", "end": "2024-02", "bullets": [B[k] for k in ["M1","M2","M3"]]},
  {"title": "Banking Operations Associate", "company": "Crestline Community Financial", "location": "Houston, TX", "start": "2021-01", "end": "2022-05", "bullets": [B[k] for k in ["C1","C2"]]}],
 "projects": [],
 "education": [{"degree": "B.B.A. in Marketing", "school": "University of Houston", "location": "Houston, TX", "end": "2020"}],
 "certs": ["HubSpot Email Marketing (2023)", "Salesforce Trailhead: CRM Basics (2024), Reports & Dashboards for Lightning Experience (2025)", "Microsoft Excel Intermediate Skills Certificate (2022)"]}
GAPS = ["No Salesforce configuration (no list views, fields, layouts created)", "No Data Loader or bulk imports (did not perform HubSpot imports)", "No Flows or validation rules", "No SQL", "No Salesforce Admin certification", "No pipeline, renewal or churn ownership (campaign/lead conversion data only)"]
if __name__ == "__main__":
    p="results/samples/Priya_CRM_Analyst_Resume.docx"; build_docx(r,p); pdf=to_pdf(p,"results/samples"); print(parse_check(pdf,r)[0])
