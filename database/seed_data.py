"""Seed data extracted from the 5 official government scheme PDFs.

IMPORTANT DESIGN CONSTRAINTS:
1. All 11 sub-scheme components across the 5 PDFs are stored separately (never grouped by PDF).
2. Every extracted eligibility rule starts with verified=0 (verified: False) until an
   administrator manually reviews and approves it. The live eligibility engine never uses
   unverified rules.
3. Every rule includes the exact PDF filename, exact PDF page number, section reference,
   and verbatim supporting quotation.
4. Contradictions and uncertainties (ST Fellowship Sci/Engg stipend on p.7, OBC Class XI-XII
   para 5(vi) vs Group 4, Free Coaching Rs. 8L summary-table-only income, PM-USP percentile,
   document currency, separate ST vs DEPwD institute lists) are explicitly preserved.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from database.db import get_connection, init_db


SCHEMES = [
    {
        "id": "st_national_fellowship",
        "name": "National Fellowship Scheme for ST Students (Part-A)",
        "parent_scheme": "National Fellowship & Scholarship for Higher Education of Scheduled Tribe Students",
        "ministry": "Ministry of Tribal Affairs, Government of India",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Fellowships for meritorious Scheduled Tribe (ST) students to pursue regular full-time "
            "M.Phil., Integrated M.Phil.+Ph.D., or Ph.D. degrees in Indian Universities/Institutes."
        ),
        "full_description": (
            "Part-A of the Central Sector Scheme fully funded by the Ministry of Tribal Affairs to "
            "provide financial assistance to meritorious Scheduled Tribe students who have passed "
            "Post-Graduation/Master Degree examinations to pursue regular, full-time M.Phil. or Ph.D. "
            "research. Total fresh fellowships: 750 per year (with sub-category priority: 38 Divyangjan, "
            "25 PVTG, 225 Female, 462 ST Others, and preference for IITs/AIIMS/IIMs/IISERs offers)."
        ),
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_title": "Guidelines: National Fellowship & Scholarship for Higher Education of Scheduled Tribe Students (2021-22 to 2025-26)",
        "pdf_total_pages": 38,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "Cover states validity '2021-22 to 2025-26' (PDF p.1); fellowship rates effective from "
            "1st April 2022 (PDF p.15, Para 8). Verify current extension or revised circulars on MoTA portal."
        ),
        "official_portal_url": "https://fellowship.tribal.gov.in",
        "grievance_portal_url": "https://www.tribal.nic.in/grievance",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Register on Fellowship Portal and DigiLocker",
                "description": "Register on https://fellowship.tribal.gov.in and on DigiLocker (Aadhaar mandatory for DigiLocker document upload).",
                "page_no": "8-9",
                "quote": "Research scholars are required to register themselves on the online fellowship portal as well as on Digi Locker since it is mandatory to upload documents through Digi Locker, for which Aadhaar is mandatory",
            },
            {
                "step_no": 2,
                "title": "Submit Online Application Form",
                "description": "Apply online once a year (portal usually opens July 1 and closes September 30) and upload required certificates via DigiLocker.",
                "page_no": "8-9",
                "quote": "The applications for research scholarship are invited through online mode once a year through online portal https://fellowship.tribal.gov.in... usually open on July 1 and close on September 30",
            },
            {
                "step_no": 3,
                "title": "University/Institute Verification",
                "description": "Nodal Officer at the University/Institute verifies physical documents against online uploads. Resubmit if marked defective by Ministry.",
                "page_no": "9-10",
                "quote": "Nodal Officer from University will verify physical documents of the research scholars uploaded by him/her on the portal.",
            },
            {
                "step_no": 4,
                "title": "Selection Committee & Merit List",
                "description": "MoTA Selection Committee prepares merit list based on PG marks (with priority slots for Divyangjan, PVTG, Female, and IIT/AIIMS/IIM/IISER offers) and publishes provisional list.",
                "page_no": "6, 10",
                "quote": "selection will be made on the basis of marks obtained in post-graduation exam.",
            },
            {
                "step_no": 5,
                "title": "Joining Formalities & Quarterly PFMS DBT Release",
                "description": "Take admission and submit joining report, signed checklist, and non-availing NOC within 1 month. PFMS releases quarterly DBT after quarterly continuation certificates.",
                "page_no": "10-12",
                "quote": "submit the joining report to the Ministry within 1 month from the date of issue of provisional award letter... Payment of Fellowship... will be made on quarterly basis, through PFMS",
            },
        ],
        "benefits": [
            {
                "component": "M.Phil. Stipend (Humanities & Social Sciences)",
                "amount": "Rs. 31,000/- per month",
                "notes": "Tenure: 2 years or submission of dissertation, whichever is earlier.",
                "page_no": "5, 7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "M.Phil. Stipend (Science / Engineering / Technology)",
                "amount": "Unknown (pending manual verification of page 7 merged table cell)",
                "notes": "Table cell on PDF p.7 is visually merged/blank in OCR; leave as Unknown until page 7 is manually verified.",
                "page_no": "7",
                "verification_status": "Requires Manual Page-7 Verification",
            },
            {
                "component": "Ph.D. Stipend (Humanities & Social Sciences)",
                "amount": "Rs. 31,000/- per month (first 2 years); Rs. 35,000/- per month (remaining 3 years)",
                "notes": "Tenure: 5 years or submission of thesis, whichever is earlier.",
                "page_no": "5, 7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Ph.D. Stipend (Science / Engineering / Technology)",
                "amount": "Unknown (pending manual verification of page 7 merged table cell)",
                "notes": "Table cell on PDF p.7 is visually merged/blank in OCR; leave as Unknown until page 7 is manually verified.",
                "page_no": "7",
                "verification_status": "Requires Manual Page-7 Verification",
            },
            {
                "component": "Contingency Grant (Annually)",
                "amount": "M.Phil: Rs. 10,000 (Humanities/SS) / Rs. 12,000 (Sci/Engg); Ph.D: Rs. 20,500 (Humanities/SS) / Rs. 25,000 (Sci/Engg)",
                "notes": "Equal to UGC rates.",
                "page_no": "7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "HRA & Escort Allowance",
                "amount": "HRA: 8%, 16% or 24% by city (or actual hostel fee excluding mess/electricity/water); Escort Allowance for Divyangjan: Rs. 2,000/- per month",
                "notes": "Hostel certificate required from Registrar/Director/Principal if residing in hostel.",
                "page_no": "7-8",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Latest coloured passport size photograph", "applicability": "All applicants", "notes": "Uploaded via portal", "page_no": "9"},
            {"doc_name": "ST / PVTG Certificate", "applicability": "All applicants", "notes": "Issued by competent authority", "page_no": "9"},
            {"doc_name": "10th / Matriculation / equivalent certificate", "applicability": "All applicants", "notes": "Proof of date of birth", "page_no": "9"},
            {"doc_name": "Divyangjan (Disability) Certificate (min 40% disability)", "applicability": "Divyangjan applicants", "notes": "Issued by State/UT competent authority", "page_no": "6, 9"},
            {"doc_name": "Post-Graduation Mark Sheet (% or CGPA + conversion formula)", "applicability": "All applicants", "notes": "University/Institute conversion formula required for CGPA", "page_no": "9"},
            {"doc_name": "Admission/Joining Certificate (M.Phil/Ph.D/Integrated)", "applicability": "Admitted scholars", "notes": "From concerned University", "page_no": "9"},
            {"doc_name": "Offer of Admission (IITs/AIIMS/IIMs/IISERs)", "applicability": "If admitted to IIT/AIIMS/IIM/IISER", "notes": "For priority consideration", "page_no": "7, 9"},
            {"doc_name": "Aadhaar Number & DigiLocker account", "applicability": "Mandatory", "notes": "Section 7 Aadhaar Act notification compliance", "page_no": "8-9"},
            {"doc_name": "Post-selection: Joining report, University NOC (non-availing other fellowship), Refund receipt (if applicable)", "applicability": "Provisionally selected scholars", "notes": "Within 1 month of award letter", "page_no": "11"},
        ],
        "deadlines": [
            {
                "label": "Typical Annual Portal Window",
                "timeline": "Usually July 1 to September 30 (verify current academic year notification on portal)",
                "status": "Verify current status",
                "page_no": "8",
                "quote": "The portal will usually open on July 1 and close on September 30 in the academic year. These dates may change, depending on the prevailing circumstances",
            }
        ],
        "highlights": {
            "total_slots": "750 fresh fellowships/year (38 Divyangjan, 25 PVTG, 225 Female, 462 ST Others)",
            "income_definition": "No income criteria",
            "institute_list_note": "Covers UGC 2(f)/12(B), Deemed Univ Sec 3, Govt-funded Univ/Colleges, and Institutes of National Importance (separate from Part-B 252 list).",
        },
    },
    {
        "id": "st_national_scholarship",
        "name": "National Scholarship Scheme (Top Class) for ST Students (Part-B)",
        "parent_scheme": "National Fellowship & Scholarship for Higher Education of Scheduled Tribe Students",
        "ministry": "Ministry of Tribal Affairs, Government of India",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "100% Central funding for meritorious ST students pursuing full-time Graduate or Post-Graduate "
            "courses in 252 notified premier institutes (Annexure-I) with gross family income up to Rs. 6.0 lakh/year."
        ),
        "full_description": (
            "Part-B of the Central Sector Scheme providing 100% funding (tuition fees up to ceiling for private "
            "institutes, books/stationery, monthly stipend, and one-time computer assistance) to ST students who "
            "secure merit admission in notified premier institutions (252 institutes in Annexure-I, kept separate "
            "from the DEPwD list). Students in these notified institutes are not eligible for ST Post-Matric Scholarship."
        ),
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_title": "Guidelines: National Fellowship & Scholarship for Higher Education of Scheduled Tribe Students (2021-22 to 2025-26)",
        "pdf_total_pages": 38,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "Cover states '2021-22 to 2025-26' (PDF p.1); scholarship rates effective 1st April 2022 (PDF p.23, Para 6); "
            "Annexure-I revised list of 252 institutes states 'for 2022-23 onwards' (PDF p.24). Confirm current status."
        ),
        "official_portal_url": "https://www.scholarships.gov.in/",
        "grievance_portal_url": "https://www.tribal.nic.in/grievance",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Register on National Scholarship Portal (NSP)",
                "description": "Register on https://www.scholarships.gov.in/ after securing merit admission in a notified Top Class Institute.",
                "page_no": "19-20",
                "quote": "Applications are invited, processed, approved and scholarship is disbursed through National Scholarship Portal (www.scholarships.gov.in/)",
            },
            {
                "step_no": 2,
                "title": "Fill Application & Upload Documents",
                "description": "Upload ST/PVTG certificate, Income Certificate (or Form-16), Fee Receipt, Bank Passbook, Qualifying Marksheet, and Institute Bona Fide Certificate before cut-off.",
                "page_no": "18, 20",
                "quote": "Following documents are required to be uploaded on the portal while filling the application online on NSP",
            },
            {
                "step_no": 3,
                "title": "Institute Nodal Officer Physical Verification",
                "description": "Institute Nodal Officer verifies uploaded documents against physical originals at no fee.",
                "page_no": "20-21",
                "quote": "Nodal Officer from the Institutes will verify the physical documents of the applicant uploaded by him/her on the portal",
            },
            {
                "step_no": 4,
                "title": "Ministry Verification & Selection List",
                "description": "MoTA conducts online verification (defective applications can be corrected & resubmitted) and publishes selection list.",
                "page_no": "21",
                "quote": "online verification of application will be done by the Ministry... list of candidates selected for the grant of scholarship will be published on website of Ministry of Tribal Affairs.",
            },
            {
                "step_no": 5,
                "title": "Annual PFMS DBT Disbursement",
                "description": "Stipend, books, and computer allowance go to student's Aadhaar-seeded Core Banking account via PFMS; tuition/admission fee goes to Institute (or reimbursed to student if already paid).",
                "page_no": "21-22",
                "quote": "Payment of Scholarship to the selected students will be made once in a year through PFMS to the accredited bank through DBT mode",
            },
        ],
        "benefits": [
            {
                "component": "Tuition Fees and Admission Fee",
                "amount": "Govt Institutes: Full admission, tuition & non-refundable charges; Private Institutes: Ceiling of Rs. 2.50 lakh per annum per student",
                "notes": "Released directly to Institute via PFMS (or reimbursed to student on submission of receipts if already paid).",
                "page_no": "19, 22",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Books & Stationery",
                "amount": "Rs. 5,000/- per annum per student",
                "notes": "Without bills/vouchers.",
                "page_no": "19",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Monthly Stipend",
                "amount": "Rs. 3,000/- per month",
                "notes": "Paid via PFMS DBT into Aadhaar-seeded bank account.",
                "page_no": "19, 22",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Computer & Accessories",
                "amount": "Rs. 45,000/- (One-time assistance during course tenure)",
                "notes": "Desktop/Laptop etc., without bills/vouchers.",
                "page_no": "19",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "ST Certificate / PVTG Certificate", "applicability": "Fresh only", "notes": "Signed and stamped by competent authority", "page_no": "20"},
            {"doc_name": "Income Certificate (or Form-16 for salaried)", "applicability": "Fresh only", "notes": "For F.Y. immediately preceding selection year, issued by State/UT designated authority", "page_no": "18, 20"},
            {"doc_name": "Fee Receipt", "applicability": "Fresh & Renewal", "notes": "Required for fee payment/reimbursement", "page_no": "20, 22"},
            {"doc_name": "Scanned copy of Bank Passbook", "applicability": "Fresh & Renewal", "notes": "Student name on passbook must match application; Core Banking & Aadhaar-seeded", "page_no": "20, 21"},
            {"doc_name": "Mark sheet / Certificate of qualifying exam", "applicability": "Fresh & Renewal", "notes": "Fresh Grad: 12th std; Fresh PG: Graduation; Renewal: Last passing semester marksheet", "page_no": "20"},
            {"doc_name": "Bona fide Certificate issued from the Institute", "applicability": "Fresh & Renewal", "notes": "Verifies current enrollment", "page_no": "20"},
            {"doc_name": "Aadhaar Number", "applicability": "Mandatory (apply within 1 month if unavailable)", "notes": "For DBT and authentication", "page_no": "21-22"},
        ],
        "deadlines": [
            {
                "label": "Annual NSP Portal Window",
                "timeline": "Tentative dates advertised annually on National Scholarship Portal (as decided by DBT Mission)",
                "status": "Verify current status",
                "page_no": "19",
                "quote": "The tentative dates of opening and closing of portal will be advertised in the National Scholarship Portal every year (as decided by DBT Mission).",
            }
        ],
        "highlights": {
            "total_slots": "No Institute-wise / State-wise / stream-wise ceiling (all verified merit-admitted eligible ST students in 252 notified institutes).",
            "income_definition": "Explicitly GROSS income from all sources (no Income Tax u/s 10 / Sec 80 deductions) <= Rs. 6.0 lakh/annum; orphan exempt.",
            "institute_list_note": "ST 252 Notified Institutes list (Annexure-I, PDF pp. 24-38); kept strictly separate from DEPwD list. Management quota excluded.",
        },
    },
    {
        "id": "pwd_pre_matric",
        "name": "Pre-Matric Scholarship for Students with Benchmark Disabilities",
        "parent_scheme": "Central Sector Umbrella Scheme of Scholarships for Students with Disabilities",
        "ministry": "Department of Empowerment of Persons with Disabilities (DEPwD), Ministry of Social Justice & Empowerment",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Financial support for Indian students with >=40% benchmark disability studying full-time in "
            "Class IX or X in Government or recognized schools, with parental income up to Rs. 2.5 lakh/year."
        ),
        "full_description": (
            "Component 1 of the DEPwD Umbrella Scheme supporting regular, full-time students with benchmark "
            "disabilities (40% or more under RPwD Act, 2016) in Classes IX and X. 25,000 slots/year (including "
            "renewals), with 50% slots reserved for female candidates."
        ),
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_title": "Revision of Guidelines: Central Sector Umbrella Scheme 'Scholarships For Students with Disabilities' (OM dated 25 September 2024)",
        "pdf_total_pages": 61,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "Issued via Office Memorandum dated 25 September 2024 with immediate effect (PDF p.1). "
            "Check https://depwd.gov.in/ for any post-2024 circulars."
        ),
        "official_portal_url": "https://www.scholarships.gov.in",
        "grievance_portal_url": "https://depwd.gov.in/",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Apply Online via National Scholarship Portal (NSP)",
                "description": "Submit online application with photo, age proof, disability certificate, UDID/enrolment, parent income certificate, fee receipt, and last qualification certificate.",
                "page_no": "5, 10",
                "quote": "Applications will be called for through National Scholarship Portal (www.scholarships.gov.in).",
            },
            {
                "step_no": 2,
                "title": "Institution & State Nodal Officer Verification",
                "description": "School verifies details on NSP; State Nodal Officer processes and digitally signs final list in PFMS. (Out-of-state students require recommendation from permanent domicile State).",
                "page_no": "10",
                "quote": "The institutions in which the candidate is studying shall also register themselves on the portal and verify the details provided by the candidates.",
            },
            {
                "step_no": 3,
                "title": "State-wise Slot Allocation & Merit Selection",
                "description": "Slots distributed state-wise; selection merit is based on higher percentage of disability (SLD without specific % treated as 40%), with older age breaking ties.",
                "page_no": "10-11",
                "quote": "Merit Criteria for Selection will be Percentage of disability as indicated in the disability certificate... In case of tie, the age will be considered, i.e., the older candidate will get preference.",
            },
            {
                "step_no": 4,
                "title": "DBT Disbursement",
                "description": "Scholarship credited directly into Aadhaar-linked bank account through DBT mode.",
                "page_no": "12",
                "quote": "the amount will be directly credited into the bank accounts of the beneficiaries linked with Aadhar through DBT mode.",
            },
        ],
        "benefits": [
            {
                "component": "Maintenance Allowance",
                "amount": "Rs. 800/- per month (Hostellers); Rs. 500/- per month (Day-scholars)",
                "notes": "Payable from April 1 or month of admission (following month if admitted after 20th) to exam completion month.",
                "page_no": "7, 12",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Disability Allowance",
                "amount": "Rs. 4,000/- per annum (Visual Impairment / Intellectual Disabilities); Rs. 2,000/- per annum (All other disabilities)",
                "notes": "Annual allowance.",
                "page_no": "7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Book Allowance",
                "amount": "Rs. 1,000/- per annum",
                "notes": "Annual allowance.",
                "page_no": "7",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Photograph", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
            {"doc_name": "Proof of age", "applicability": "All applicants", "notes": "Prescribed format on NSP", "page_no": "10"},
            {"doc_name": "Valid Disability Certificate (40% or more)", "applicability": "Mandatory", "notes": "Issued by competent authority under RPwD Act 2016", "page_no": "5, 10"},
            {"doc_name": "UDID / UDID Enrolment", "applicability": "Mandatory", "notes": "Required under General Conditions", "page_no": "5"},
            {"doc_name": "Aadhaar based biometric authentication", "applicability": "Mandatory", "notes": "Required under General Conditions & DBT", "page_no": "5, 12"},
            {"doc_name": "Parental Income Certificate", "applicability": "Mandatory", "notes": "Revenue Officer certificate for self-employed; consolidated certificate for additional income", "page_no": "7, 10"},
            {"doc_name": "Tuition fees receipt", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
            {"doc_name": "Last academic qualification certificate", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
        ],
        "deadlines": [
            {
                "label": "NSP Portal Schedule",
                "timeline": "Notified on National Scholarship Portal (www.scholarships.gov.in)",
                "status": "Verify current status",
                "page_no": "10",
                "quote": "submit their application through the on-line system within the last date prescribed for receipt of applications.",
            }
        ],
        "highlights": {
            "total_slots": "25,000/year (including renewals); 50% reserved for female candidates.",
            "income_definition": "Parental income ceiling Rs. 2.5 lakh/annum (not explicitly defined as IT-gross in PDF 2; Revenue Officer certificate required for self-employed).",
            "selection_rule": "Ranked by disability percentage (higher % prioritized; older age breaks ties).",
        },
    },
    {
        "id": "pwd_post_matric",
        "name": "Post-Matric Scholarship for Students with Benchmark Disabilities",
        "parent_scheme": "Central Sector Umbrella Scheme of Scholarships for Students with Disabilities",
        "ministry": "Department of Empowerment of Persons with Disabilities (DEPwD), Ministry of Social Justice & Empowerment",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Scholarship for Indian students with >=40% benchmark disability pursuing Class XI to Master's "
            "Degree/Diploma courses (including correspondence/distance), with income up to Rs. 2.5 lakh/year."
        ),
        "full_description": (
            "Component 2 of the DEPwD Umbrella Scheme covering Class XI, XII, post-matriculation diplomas/certificates, "
            "Bachelor's and Master's degrees in UGC/AICTE/recognized institutions (including correspondence/distance education). "
            "17,000 slots/year (including renewals), 50% reserved for female candidates."
        ),
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_title": "Revision of Guidelines: Central Sector Umbrella Scheme 'Scholarships For Students with Disabilities' (OM dated 25 September 2024)",
        "pdf_total_pages": 61,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "Issued via Office Memorandum dated 25 September 2024 with immediate effect (PDF p.1). "
            "Confirm latest status on https://depwd.gov.in/ and NSP."
        ),
        "official_portal_url": "https://www.scholarships.gov.in",
        "grievance_portal_url": "https://depwd.gov.in/",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Submit Online Application on NSP",
                "description": "Apply online on www.scholarships.gov.in with required certificates and fee receipts before the deadline.",
                "page_no": "10",
                "quote": "Applications will be called for through National Scholarship Portal (www.scholarships.gov.in).",
            },
            {
                "step_no": 2,
                "title": "Institute & State Verification",
                "description": "Institute verifies details on NSP; State Nodal Officer processes and digitally signs final list in PFMS.",
                "page_no": "10",
                "quote": "The institutions in which the candidate is studying shall also register themselves on the portal and verify the details",
            },
            {
                "step_no": 3,
                "title": "Merit Selection & Renewal Rules",
                "description": "Selected by disability % within state-wise slots. First exam failure is eligible for renewal under Post-Matric (2nd failure excluded until promotion).",
                "page_no": "10-11",
                "quote": "If a student with benchmark disabilities pursuing courses in case of Post-Matric scholarship fails in the examination for the first time, the award may be renewed.",
            },
            {
                "step_no": 4,
                "title": "Aadhaar-linked DBT Payment",
                "description": "Credited directly to Aadhaar-linked bank account via DBT.",
                "page_no": "12",
                "quote": "the amount will be directly credited into the bank accounts of the beneficiaries linked with Aadhar through DBT mode.",
            },
        ],
        "benefits": [
            {
                "component": "Admission & Tuition Fee Reimbursement",
                "amount": "Up to Rs. 1.40 lakh per annum (subject to actual amount)",
                "notes": "Employed students within income ceiling are eligible only for reimbursement of compulsorily payable non-refundable fees.",
                "page_no": "8",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Miscellaneous Fee Reimbursement",
                "amount": "Up to Rs. 10,000/- per annum (actual)",
                "notes": "Library, Sports, Medical exam and other compulsory fees.",
                "page_no": "8",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Maintenance Allowance",
                "amount": "Rs. 1,200/- per month (Hostellers); Rs. 650/- per month (Day-scholars)",
                "notes": "Not paid during remunerated MBBS internship/practical training.",
                "page_no": "8, 12",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Disability Allowance & Book Allowance",
                "amount": "Disability: Rs. 4,000/annum (Visual/Intellectual) or Rs. 2,000/annum (others); Books: Rs. 1,500/annum",
                "notes": "Annual allowances.",
                "page_no": "8",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Photograph", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
            {"doc_name": "Proof of age", "applicability": "All applicants", "notes": "Prescribed format", "page_no": "10"},
            {"doc_name": "Valid Disability Certificate (40% or more)", "applicability": "Mandatory", "notes": "Issued by competent authority", "page_no": "5, 10"},
            {"doc_name": "UDID / UDID Enrolment", "applicability": "Mandatory", "notes": "Required under General Conditions", "page_no": "5"},
            {"doc_name": "Aadhaar biometric authentication", "applicability": "Mandatory", "notes": "Required under General Conditions & DBT", "page_no": "5, 12"},
            {"doc_name": "Parental Income Certificate", "applicability": "Mandatory", "notes": "Combined with student's own income if employed; Revenue Officer cert for self-employed", "page_no": "7-8, 10"},
            {"doc_name": "Tuition fees receipt", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
            {"doc_name": "Last academic qualification certificate", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
        ],
        "deadlines": [
            {
                "label": "NSP Portal Schedule",
                "timeline": "Notified on National Scholarship Portal (www.scholarships.gov.in)",
                "status": "Verify current status",
                "page_no": "10",
                "quote": "submit their application through the on-line system within the last date prescribed for receipt of applications.",
            }
        ],
        "highlights": {
            "total_slots": "17,000/year (including renewals); 50% reserved for female candidates.",
            "income_definition": "Parental income ceiling Rs. 2.5 lakh/annum (if student is employed, student + parent/guardian combined income <= Rs. 2.5 lakh).",
            "exclusions": "Excludes same-stage different-subject study (except LLB/BEd/BElEd after BA/BSc/BE) and Aircraft/Pilot/Ship Dufferin/Military College Dehradun/Pre-exam training centres.",
        },
    },
    {
        "id": "pwd_top_class",
        "name": "Top Class Education Scholarship for Students with Benchmark Disabilities",
        "parent_scheme": "Central Sector Umbrella Scheme of Scholarships for Students with Disabilities",
        "ministry": "Department of Empowerment of Persons with Disabilities (DEPwD), Ministry of Social Justice & Empowerment",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Scholarship for students with >=40% disability pursuing regular Graduate or Post-Graduate "
            "Degree/Diploma in DEPwD-notified Institutes of Excellence (Annexure-I), income up to Rs. 8 lakh/year."
        ),
        "full_description": (
            "Component 3 of the DEPwD Umbrella Scheme providing tuition reimbursement up to Rs. 1.90 lakh/year, "
            "maintenance, special reader/escort allowance, one-time Rs. 45,000 laptop grant, and Rs. 30,000 aids/assistive "
            "devices grant for full-time regular courses in DEPwD-notified Institutes of Excellence (375 entries in "
            "Annexure-I, kept separate from ST list). 300 slots/year (including renewals), 50% female reservation."
        ),
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_title": "Revision of Guidelines: Central Sector Umbrella Scheme 'Scholarships For Students with Disabilities' (OM dated 25 September 2024)",
        "pdf_total_pages": 61,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "OM dated 25 September 2024 (PDF p.1); Aids & Assistive Devices list cites O.M. dated 09.07.2024 (PDF p.10). "
            "Verify current notified institute additions/deletions on https://depwd.gov.in/."
        ),
        "official_portal_url": "https://www.scholarships.gov.in",
        "grievance_portal_url": "https://depwd.gov.in/",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Confirm Admission in DEPwD-Notified Institute (Annexure-I)",
                "description": "Must be enrolled in a regular full-time Graduate/PG Degree or Diploma course (not distance/part-time/weekend) in a DEPwD-notified Institute of Excellence.",
                "page_no": "9",
                "quote": "admissible only for pursuing Graduate and Post graduate Degree/Diploma courses in Institutes of Excellence in Education as notified by the Department... at Annexure- I.",
            },
            {
                "step_no": 2,
                "title": "Apply Online on National Scholarship Portal (NSP)",
                "description": "Submit application on www.scholarships.gov.in with required documents.",
                "page_no": "10",
                "quote": "Applications will be called for through National Scholarship Portal (www.scholarships.gov.in).",
            },
            {
                "step_no": 3,
                "title": "Institute & State Verification + Selection",
                "description": "Institute and State Nodal Officer verify credentials; selection based on disability % within state-wise distributed slots.",
                "page_no": "10-11",
                "quote": "Merit Criteria for Selection will be Percentage of disability as indicated in the disability certificate.",
            },
            {
                "step_no": 4,
                "title": "Submit Bills for 1st-Year Equipment Grants & Receive DBT",
                "description": "Submit purchase bills/vouchers for Laptop/Computer (Rs. 45,000) and Aids/Assistive Devices (Rs. 30,000) for reimbursement; DBT into Aadhaar-linked bank account.",
                "page_no": "9-10, 12",
                "quote": "student has to submit requisite documents viz., bill/receipt as proof of purchase of the Laptop/Computer",
            },
        ],
        "benefits": [
            {
                "component": "Admission & Tuition Fee Reimbursement",
                "amount": "Up to Rs. 1.90 lakh per annum (subject to actual amount)",
                "notes": "Plus up to Rs. 10,000/annum for library, sports, medical exam & other compulsory fees.",
                "page_no": "9",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Computer / Laptop with Accessories",
                "amount": "Rs. 45,000/- one-time grant in 1st year",
                "notes": "Requires bill/receipt as proof of purchase.",
                "page_no": "9",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Aids and Assistive Devices",
                "amount": "Rs. 30,000/- one-time grant in 1st year",
                "notes": "Bills/vouchers required; per O.M. dated 09.07.2024; beneficiary must not have claimed under ADIP scheme in last 3 years.",
                "page_no": "9-10",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Maintenance, Special & Book Allowances",
                "amount": "Maintenance: Rs. 3,000/mo (Hostellers) / Rs. 1,500/mo (Day-scholars); Special (Reader/Escort/Helper): Rs. 2,000/mo; Books: Rs. 5,000/annum",
                "notes": "One-time award in lifetime.",
                "page_no": "9-10",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Photograph & Proof of age", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
            {"doc_name": "Valid Disability Certificate (40%+) & UDID/UDID enrolment", "applicability": "Mandatory", "notes": "Issued by competent authority", "page_no": "5, 10"},
            {"doc_name": "Aadhaar biometric authentication", "applicability": "Mandatory", "notes": "Required for DBT", "page_no": "5, 12"},
            {"doc_name": "Parental Income Certificate", "applicability": "Mandatory", "notes": "Revenue Officer cert for self-employed", "page_no": "7, 10"},
            {"doc_name": "Tuition fees receipt & Last academic qualification certificate", "applicability": "All applicants", "notes": "Uploaded on NSP", "page_no": "10"},
            {"doc_name": "Bills/Receipts for Laptop/Computer & Aids/Assistive Devices", "applicability": "For 1st-year reimbursement claims", "notes": "Proof of purchase required", "page_no": "9"},
        ],
        "deadlines": [
            {
                "label": "NSP Portal Schedule",
                "timeline": "Notified on National Scholarship Portal (www.scholarships.gov.in)",
                "status": "Verify current status",
                "page_no": "10",
                "quote": "submit their application through the on-line system within the last date prescribed for receipt of applications.",
            }
        ],
        "highlights": {
            "total_slots": "300/year (including renewals); 50% reserved for female candidates.",
            "income_definition": "Parental annual income ceiling Rs. 8 lakh.",
            "institute_list_note": "DEPwD Annexure-I Notified Institutes of Excellence (375 entries, PDF pp. 33-61); kept strictly separate from ST 252 list.",
        },
    },
    {
        "id": "pwd_national_fellowship",
        "name": "National Fellowship for Persons with Benchmark Disabilities (NFPwD)",
        "parent_scheme": "Central Sector Umbrella Scheme of Scholarships for Students with Disabilities",
        "ministry": "DEPwD (Implementing Agency: NDFDC; Selection via NTA UGC-NET / UGC-CSIR NET)",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Research fellowship (200 fresh fellows/year, no income ceiling) for candidates with >=40% "
            "disability pursuing regular full-time M.Phil./Ph.D. in Indian universities, selected via NET scores."
        ),
        "full_description": (
            "Component 5 (Section 12) of the DEPwD Umbrella Scheme providing JRF/SRF-equivalent fellowships for "
            "regular full-time M.Phil. (restricted to UGC-permitted M.Phil programmes) and Ph.D. in Science, "
            "Humanities, or Social Science. 200 slots/year (150 UGC-NET, 50 UGC-CSIR NET, transferable). "
            "Implemented by NDFDC. No income ceiling."
        ),
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_title": "Revision of Guidelines: Central Sector Umbrella Scheme 'Scholarships For Students with Disabilities' (OM dated 25 September 2024)",
        "pdf_total_pages": 61,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "OM dated 25 September 2024 (PDF p.1). Note on p.5 & p.13 states M.Phil in Clinical Psychology & "
            "Psychiatric Social Work allowed by UGC till '2025-26 academic session only' — verify current UGC M.Phil status."
        ),
        "official_portal_url": "https://depwd.gov.in/",
        "grievance_portal_url": "https://depwd.gov.in/",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Appear in UGC-NET or UGC-CSIR NET (Apply for both JRF & NET)",
                "description": "Selection is made from benchmark disability candidates who applied for both JRF & NET in NTA UGC-NET / CSIR-NET and qualified for NET only.",
                "page_no": "14, 16",
                "quote": "The merit list will be prepared by NTA on all India basis from amongst the eligible candidates belonging to the category of 'benchmark disability' who apply for both- JRF and NET, but qualify for NET only.",
            },
            {
                "step_no": 2,
                "title": "Secure Regular Full-Time M.Phil./Ph.D. Admission",
                "description": "If not already admitted, take regular full-time admission in a covered UGC-recognized/NAAC-accredited/Govt/INI institution within 3 years from award date.",
                "page_no": "13, 16-17",
                "quote": "take admission for regular and full time M. Phil./Ph. D. in a recognized research institution at the first available opportunity but not later than three years from the date of award of fellowship.",
            },
            {
                "step_no": 3,
                "title": "Nodal Officer Verification & Department Approval",
                "description": "University Nodal Officer verifies genuineness of PwD certificate and documents and forwards to DEPwD for final approval; Award letters issued on Department website.",
                "page_no": "17",
                "quote": "After the documents of NFPwD awardees are verified by Nodal Officers of universities/ institutions, the same will be sent to the Department for final approval.",
            },
            {
                "step_no": 4,
                "title": "Monthly Certification & NDFDC PFMS DBT Release",
                "description": "University confirms joining/continuation on Scholarship & Fellowship Management Portal; NDFDC digitally signs PFMS files for monthly DBT into Aadhaar-linked bank account.",
                "page_no": "17",
                "quote": "Based on this certification, the research scholars would be released fellowship every month... digitally signed by the authorized signatory of the NDFDC on PFMS",
            },
        ],
        "benefits": [
            {
                "component": "Fellowship Stipend (All Subjects)",
                "amount": "Rs. 37,000/- per month (JRF pattern for 2 years); Rs. 42,000/- per month (SRF pattern for max 3 subsequent years)",
                "notes": "Upgradation from JRF to SRF subject to satisfactory progress after 2 years; max total tenure 5 years.",
                "page_no": "14-15",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Contingency Grant",
                "amount": "Humanities/SS/Commerce/Arts: Rs. 10,000 p.a. (yrs 1-2), Rs. 20,500 p.a. (remaining); Sci/Engg/Tech: Rs. 12,000 p.a. (yrs 1-2), Rs. 25,000 p.a. (remaining)",
                "notes": "At par with UGC fellowships.",
                "page_no": "15",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Escort / Reader Assistance",
                "amount": "Rs. 2,000/- per month",
                "notes": "Subject to verification of respective Nodal Officer of University/Institute.",
                "page_no": "15-16",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "House Rent Allowance (HRA)",
                "amount": "9%, 18%, or 27% (by city norms) if not provided hostel accommodation",
                "notes": "If hostel provided: hostel fee only (excl. mess/electricity/water). Refusing offered hostel forfeits HRA. Monthly confirmation certificate required.",
                "page_no": "16",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Valid Certificate of Disability (40% or more)", "applicability": "Mandatory", "notes": "Genuineness verified by University Nodal Officer", "page_no": "5, 14, 17"},
            {"doc_name": "UDID / UDID Enrolment & Aadhaar biometric authentication", "applicability": "Mandatory", "notes": "Under General Conditions; Aadhaar-linked bank account required for DBT", "page_no": "5, 17"},
            {"doc_name": "UGC-NET / UGC-CSIR NET Score / Qualification", "applicability": "Mandatory", "notes": "Applied for both JRF & NET, qualified for NET only", "page_no": "16"},
            {"doc_name": "Declaration of non-receipt of any other fellowship/salary/monetary benefit", "applicability": "Mandatory", "notes": "Scholar cannot hold any paid/unpaid appointment or other fellowship", "page_no": "14"},
            {"doc_name": "Monthly HRA Confirmation Certificate & Joining/Continuation Certification", "applicability": "Ongoing fellows", "notes": "Submitted to/by University on portal", "page_no": "16-17"},
            {"doc_name": "Standalone registration upload checklist", "applicability": "Not specified in the PDF", "notes": "Section 12 does not include a separate registration upload checklist table beyond the items above.", "page_no": "13-17"},
        ],
        "deadlines": [
            {
                "label": "UGC-NET / CSIR-NET & Admission Window",
                "timeline": "Merit list drawn from NTA UGC-NET/CSIR-NET; admission must be taken within 3 years from date of award",
                "status": "Verify current status",
                "page_no": "16-17",
                "quote": "not later than three years from the date of award of fellowship.",
            }
        ],
        "highlights": {
            "total_slots": "200/year + ongoing cases (150 UGC-NET, 50 UGC-CSIR NET; transferable).",
            "income_definition": "No income ceiling (PDF p.6).",
            "exclusions": "University/College/Educational Institution/Central/State/UT Govt employees are excluded even on Study Leave/EOL.",
        },
    },
    {
        "id": "pwd_national_overseas",
        "name": "National Overseas Scholarship for Students with Benchmark Disabilities (NOS)",
        "parent_scheme": "Central Sector Umbrella Scheme of Scholarships for Students with Disabilities",
        "ministry": "Department of Empowerment of Persons with Disabilities (DEPwD), Ministry of Social Justice & Empowerment",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Covers full foreign tuition, living allowance (US$15,400/GBP 9,900 p.a.), airfare, and visa for "
            "Indian PwD students (<35 yrs, >=55% marks, income <=Rs. 8 lakh) pursuing Master's or Ph.D. abroad."
        ),
        "full_description": (
            "Component 4 (Section 13) of the DEPwD Umbrella Scheme supporting students with >=40% benchmark "
            "disability to pursue Master's Degree (1-3 yrs) or Ph.D. (up to 4 yrs) at top 500 QS-ranked foreign "
            "universities (or top disability-studies universities). 20 fresh slots/year + ongoing cases; 30% female reservation."
        ),
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_title": "Revision of Guidelines: Central Sector Umbrella Scheme 'Scholarships For Students with Disabilities' (OM dated 25 September 2024)",
        "pdf_total_pages": 61,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "OM dated 25 September 2024 (PDF p.1); airfare reimbursement condition effective from 1st April 2022 (PDF p.20). "
            "Check https://depwd.gov.in/ for current portal status and open cycle."
        ),
        "official_portal_url": "https://depwd.gov.in/",
        "grievance_portal_url": "https://depwd.gov.in/",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Submit Application Form to DEPwD / Portal",
                "description": "Download application form from https://depwd.gov.in/ (or apply via online portal once operational), enclosing documents, Employer NOC (if employed), and Police Verification Report.",
                "page_no": "21",
                "quote": "The candidates shall send duly filled up application form (available on Department's website https://depwd.gov.in/) enclosing therewith requisite documents to this Department.",
            },
            {
                "step_no": 2,
                "title": "Screening, Selection Committee & Embassy Verification",
                "description": "Screening Committee shortlists; Selection Committee draws merit list; DEPwD obtains Embassy Verification Report of foreign university/course before final award.",
                "page_no": "21, 24",
                "quote": "The eligible candidates shortlisted by the Screening Committee shall be placed before the Selection Committee... Embassy Verification Report about the course, university/institute before granting award letter",
            },
            {
                "step_no": 3,
                "title": "Complete Bond, Solvency & Document Verification (Within 6 Months)",
                "description": "Within 6 months of confirmation letter, verify original documents and execute Rs. 50,000 Surety Bond (2 sureties) + Solvency Certificates; join course abroad within 3 years of award letter.",
                "page_no": "21-22",
                "quote": "complete all the procedures like verification of original documents, submission of Bonds, Solvency Certificates etc., within six months... join the course... within three years from the date of the award letter.",
            },
            {
                "step_no": 4,
                "title": "Disbursement via Indian Mission Abroad (MEA)",
                "description": "Indian Mission pays tuition directly to university and disburses maintenance/contingency/test/airfare allowances (bi-annual progress report mandatory after 1st semester).",
                "page_no": "24-25",
                "quote": "Disbursement of scholarship amount/reimbursement of miscellaneous expenses etc. incurred by candidate will be done by Ministry of External Affairs (MEA) through Indian Missions abroad.",
            },
        ],
        "benefits": [
            {
                "component": "Tuition Fee",
                "amount": "As per actual",
                "notes": "Paid directly by Indian Mission abroad to foreign university.",
                "page_no": "18, 24",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Annual Maintenance & Contingency Allowance",
                "amount": "US & Other: US$ 15,400 p.a. maintenance + US$ 1,500 p.a. contingency; UK: GBP 9,900 p.a. maintenance + GBP 1,100 p.a. contingency",
                "notes": "Supplementing via RA/TA permitted up to US$ 2,400 p.a. (UK: GBP 1,560 p.a.) without reduction.",
                "page_no": "18-20",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Travel, Visa, Insurance & Exam Fees",
                "amount": "Economy airfare (BLCL/ATT/IRCTC), Visa fees (actual INR), Medical insurance (actual), GRE/GMAT/TOEFL/IELTS (one-time actual up to Rs. 50,000), Poll tax & medical tests (actual), Incidental & Equipment ($20 each)",
                "notes": "Up to 4 years for Ph.D., 1-3 years for Master's; return to India within 1 month of course completion (or stay without financial support).",
                "page_no": "19-22",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Application form (depwd.gov.in / portal)", "applicability": "All applicants", "notes": "Duly filled", "page_no": "21"},
            {"doc_name": "Valid Disability Certificate (40%+) & UDID/UDID enrolment", "applicability": "Mandatory", "notes": "Medical assessment report may also be sought post-award", "page_no": "5, 22"},
            {"doc_name": "Aadhaar authentication", "applicability": "Mandatory", "notes": "Under General Conditions", "page_no": "5"},
            {"doc_name": "Bachelor's / Master's Marksheets (>=55%) + attested CGPA conversion formula", "applicability": "Mandatory", "notes": "55% in Bachelor's for Master's; 55% in Master's for Ph.D.", "page_no": "18"},
            {"doc_name": "Unconditional/Conditional Admission Offer from Top 500 QS Foreign University", "applicability": "Mandatory", "notes": "Exception for best-ranking disability studies universities", "page_no": "18"},
            {"doc_name": "Employer NOC (if employed) & Police Verification Report", "applicability": "Mandatory (NOC if employed)", "notes": "Enclosed with application", "page_no": "21"},
            {"doc_name": "Surety Bond (Rs. 50,000, 2 sureties) & Solvency Certificate (Rs. 50,000 each) + Undertakings", "applicability": "Selected awardees", "notes": "Within 6 months of confirmation letter", "page_no": "21-22"},
        ],
        "deadlines": [
            {
                "label": "Post-Selection Deadlines",
                "timeline": "6 months from confirmation for Bond/Solvency; 3 years from award letter to join abroad",
                "status": "Verify current status",
                "page_no": "21-22",
                "quote": "within six months, otherwise the award letter will be automatically cancelled... join the course... within three years from the date of the award letter.",
            }
        ],
        "highlights": {
            "total_slots": "20/year + ongoing cases; 30% reserved for female candidates.",
            "income_definition": "Parental income ceiling Rs. 8 lakh (Summary Table p.6).",
            "exclusions": "No Diploma/PG Diploma/Certificate courses; topics on Indian Culture/Heritage/History/India-based Social Studies excluded; age must be < 35 as on 1st April.",
        },
    },
    {
        "id": "pwd_free_coaching",
        "name": "Free Coaching Scholarship for Students with Disabilities",
        "parent_scheme": "Central Sector Umbrella Scheme of Scholarships for Students with Disabilities",
        "ministry": "Department of Empowerment of Persons with Disabilities (DEPwD), Ministry of Social Justice & Empowerment",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Free physical coaching (no online coaching) + monthly stipend & book allowance for Indian students "
            "with >=40% disability preparing for UPSC, SSC, RRB, Banking/PSU, JEE, NEET, CLAT, CAT, GATE, NET, CUET."
        ),
        "full_description": (
            "Component 6 (Section 14) of the DEPwD Umbrella Scheme providing coaching at National Institutes, CRCs, "
            "and empanelled Government Universities/Institutes (min 16 hrs/week physical coaching; online coaching not "
            "supported). 1,000 slots/year (60% Govt job exams, 40% entrance exams); 30% female reservation. "
            "NOTE: Summary table (p.6) lists Rs. 8 lakh parental income ceiling, while Sec 14.7 (p.28) omits the ceiling amount."
        ),
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_title": "Revision of Guidelines: Central Sector Umbrella Scheme 'Scholarships For Students with Disabilities' (OM dated 25 September 2024)",
        "pdf_total_pages": 61,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "OM dated 25 September 2024 (PDF p.1). Income ceiling verification pending authoritative clarification beyond summary table."
        ),
        "official_portal_url": "Not specified in the PDF",
        "grievance_portal_url": "https://depwd.gov.in/",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Apply to Empanelled Implementing Agency (Offline or Online)",
                "description": "Applications are invited directly by respective Implementing Agencies (National Institutes, CRCs, or approved Central/State Universities) in OFFLINE or ONLINE mode.",
                "page_no": "26-27, 29",
                "quote": "Application for free coaching will be invited by respective Implementing Agencies in OFFLINE or ONLINE mode",
            },
            {
                "step_no": 2,
                "title": "Original Document Verification by Implementing Agency",
                "description": "Implementing Agency verifies original educational, UDID/disability certificate, and income documents and submits shortlisted list to DEPwD.",
                "page_no": "27-28",
                "quote": "The Implementing Agency shall check the credentials relating to educational, UDID card/disability certificate, income etc. of the students coached by them from the originals",
            },
            {
                "step_no": 3,
                "title": "Attend Physical Coaching (Min 16 hrs/week, >=70% Biometric Attendance)",
                "description": "Attend on-campus physical coaching (online coaching not supported) with Aadhaar-based biometric attendance >= 70% monthly for stipend eligibility.",
                "page_no": "26-27, 30",
                "quote": "A minimum 70% monthly attendance is a prerequisite for the candidates to be eligible for stipend/maintenance and disability allowance for a particular month.",
            },
        ],
        "benefits": [
            {
                "component": "Coaching Course Fee (Paid to Implementing Agency via CNA)",
                "amount": "Up to Rs. 75,000 (UPSC/SPSC, JEE/NEET, GATE: 9-12 months); Up to Rs. 40,000 (SSC/RRB, Banking/PSU, CLAT, CAT/CMAT, CA-CPT, TET/NET, CUET: 6-9 months)",
                "notes": "Minimum 16 hours/week physical coaching mandatory.",
                "page_no": "29-30",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Stipend / Maintenance Allowance",
                "amount": "Rs. 4,000/- per month",
                "notes": "Requires >= 70% monthly Aadhaar biometric attendance; paid via DBT for actual coaching months or max duration, whichever is less.",
                "page_no": "27, 30",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Disability Allowance & Book Allowance",
                "amount": "Disability Allowance: Rs. 2,000/- per month; Book Allowance: Rs. 5,000/- per course (one-time)",
                "notes": "Disbursed through DBT into Aadhaar-enabled bank account.",
                "page_no": "30",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Valid Disability Certificate (40% or more)", "applicability": "Mandatory", "notes": "Issued by competent authority", "page_no": "28"},
            {"doc_name": "UDID Number or UDID Enrolment Number", "applicability": "Mandatory", "notes": "Explicitly mandatory in Sec 14.7(iv)", "page_no": "28"},
            {"doc_name": "Aadhaar Number or Aadhaar Enrolment Number", "applicability": "Mandatory", "notes": "Explicitly mandatory in Sec 14.7(iii)", "page_no": "28"},
            {"doc_name": "Educational Qualification Proof", "applicability": "Mandatory", "notes": "Class XII passed/studying for 12th-level exams; Bachelor's completed/final year for grad-level exams", "page_no": "27-28"},
            {"doc_name": "Income Proof", "applicability": "Checked by Implementing Agency", "notes": "Originals checked by IA; exact Rs. 8L threshold left Unknown pending verification beyond table", "page_no": "6, 27"},
            {"doc_name": "Declaration of not availing any other Govt coaching scheme", "applicability": "Mandatory", "notes": "Precluded from other Centre/State coaching schemes", "page_no": "29"},
        ],
        "deadlines": [
            {
                "label": "Implementing Agency Schedule",
                "timeline": "Not specified in the PDF (invited by respective Implementing Agencies)",
                "status": "Verify current status",
                "page_no": "29",
                "quote": "Application for free coaching will be invited by respective Implementing Agencies in OFFLINE or ONLINE mode",
            }
        ],
        "highlights": {
            "total_slots": "1,000/year (600 Govt jobs across 5 disability buckets; 400 entrance exams); 30% female reservation.",
            "income_definition": "Unknown — Summary table (p.6) states Rs. 8 lakh, but Sec 14.7 (p.28) does not state an income ceiling. Left as Unknown until verified from authoritative source beyond summary table.",
            "exclusions": "Online coaching is NOT supported; can be availed only once.",
        },
    },
    {
        "id": "obc_ebc_dnt_post_matric",
        "name": "Post-Matric Scholarship for OBC, EBC and DNT Students (Centrally Sponsored)",
        "parent_scheme": "Centrally Sponsored Scheme of Post-Matric Scholarship for OBC, EBC and DNT Students for studying in India",
        "ministry": "Ministry of Social Justice & Empowerment / State Governments & UT Administrations",
        "scheme_type": "Centrally Sponsored Scheme (60:40; 90:10 NE/Uttarakhand/HP; 100% UTs w/o legislature)",
        "short_description": (
            "Post-matriculation financial assistance (Rs. 5,000 to Rs. 20,000/year) and Freeship Card for "
            "OBC, EBC, and DNT students in India with annual family/combined income up to Rs. 2.50 lakh."
        ),
        "full_description": (
            "Centrally Sponsored Scheme awarded by the student's domicile State/UT for OBC, EBC, and DNT students "
            "studying in recognized post-matriculation/post-secondary courses (Groups 1-4) in AISHE/UDISE-coded "
            "institutions. Introduces a Freeship Card for admission without pre-payment of fees. "
            "NOTE: Contains an explicit contradiction on Class XI-XII eligibility between Para 3(d)/Group 4 (p.1) "
            "and Para 5(vi) (p.3); Class XI-XII status is returned as Unknown until resolved."
        ),
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_title": "(B) Centrally Sponsored Scheme of Post-Matric Scholarship for OBC, EBC and DNT Students for studying in India",
        "pdf_total_pages": 17,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "Uploaded PDF (pages 12-28 excerpt) bears no issue date or validity end year; mentions 2021-22 DBT rollout "
            "and NAAC/NBA accreditation before 2024 for 2025-26 onwards (PDF p.2, p.9). Confirm current guidelines."
        ),
        "official_portal_url": "https://www.scholarships.gov.in",
        "grievance_portal_url": "Not specified in the PDF (State portal / mobile app / Institute GRO)",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Register for Freeship Card on State/NSP Portal",
                "description": "Before admission, register on State scholarship portal/NSP with Aadhaar ID/EID, intended course, and 7-day fee payment undertaking. Portal verifies within 30 days (or auto-generates via DigiLocker) and issues Freeship Card valid for 1 year.",
                "page_no": "7-8, 13",
                "quote": "register for issuance of a Freeship Card on the respective scholarship portal giving the details like the Aadhaar number, the name of the course... and an undertaking that the institution's charges would be paid within 7 working days",
            },
            {
                "step_no": 2,
                "title": "Take Admission Without Fee Pre-Payment & Apply Same Day",
                "description": "Present Freeship Card for admission without pre-payment of tuition/hostel fee; apply for scholarship on IT portal on the same day as admission.",
                "page_no": "7-8",
                "quote": "apply on the IT portal for the scholarship, along with documents needs to be uploaded as notified by the prescribed authority, on the same day as the date of admission into the institution.",
            },
            {
                "step_no": 3,
                "title": "Verification & Auto-Renewal",
                "description": "Institute confirms admission on day of admission; data auto-verified via DigiLocker (or manual within 30 days). Renewals are automatic on promotion + 75% Aadhaar-based attendance.",
                "page_no": "8-9, 13",
                "quote": "On the day of admission itself, the institution shall verify on the scholarship portal... The renewals should be automatic based on promotion to the next class and having the required attendance",
            },
            {
                "step_no": 4,
                "title": "Direct DBT Payment to Student Account",
                "description": "Both State and Central share paid directly into student's account via DBT / Aadhaar Payment Bridge (AePS/PFMS); student pays institute within 7 working days.",
                "page_no": "7, 9, 12",
                "quote": "paid directly into the account of the students ONLY through DBT preferably through an Aadhaar Based Payment System (Aadhaar Payment Bridge)",
            },
        ],
        "benefits": [
            {
                "component": "Group 1: Degree & PG Level Professional Courses",
                "amount": "Academic Allowance Rs. 10,000 + Tuition Fee Rs. 10,000 = Rs. 20,000/year",
                "notes": "Medicine, Engg, Tech, Planning, Architecture, Design, Management, CA/ICWA/CS/ICFA, MPhil/PhD, LLB/LLM, Commercial Pilot (max 20 slots). States may top up.",
                "page_no": "1, 7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Group 2: Other Professional Degree/Diploma/Certificate",
                "amount": "Academic Allowance Rs. 8,000 + Tuition Fee Rs. 5,000 = Rs. 13,000/year",
                "notes": "Pharmacy, Nursing, Mass Comm, Hotel Mgmt, ITI/Polytechnic (10+2 entrance), etc.",
                "page_no": "1, 7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Group 3: Other Graduate & Post Graduate Courses",
                "amount": "Academic Allowance Rs. 6,000 + Tuition Fee Rs. 2,000 = Rs. 8,000/year",
                "notes": "BA, B.Sc., B.Com., MA, M.Sc., M.Com., etc. (Online/correspondence students get Tuition Fee only, no Academic Allowance).",
                "page_no": "1, 7",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Group 4: Post-Matriculation (Post-Class X) Non-Degree Courses",
                "amount": "Academic Allowance Rs. 5,000 + Tuition Fee Rs. 0 = Rs. 5,000/year",
                "notes": "Class XI-XII eligibility is flagged Unknown due to contradiction between Para 5(vi) (p.3) and Para 3(d) Group 4 (p.1).",
                "page_no": "1, 3, 7",
                "verification_status": "Contradiction Requires Clarification",
            },
            {
                "component": "Freeship Card Entitlement",
                "amount": "Admission without pre-payment of tuition and hostel fees",
                "notes": "Valid 1 year for fresh admission; entire course duration for renewals.",
                "page_no": "2, 7-8",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Aadhaar ID / Aadhaar EID (demo-auth)", "applicability": "Mandatory", "notes": "Required at Freeship Card registration & renewals", "page_no": "7, 13"},
            {"doc_name": "Undertaking to pay institution charges within 7 working days", "applicability": "Mandatory for Freeship Card", "notes": "Submitted on scholarship portal", "page_no": "7"},
            {"doc_name": "Passport size photograph", "applicability": "Until paperless DigiLocker linking is active", "notes": "Sec 16(d) states no uploads once DigiLocker/DB linking is active", "page_no": "7, 13"},
            {"doc_name": "Certificates/diploma/degree of all examinations passed", "applicability": "Until paperless DigiLocker linking is active", "notes": "Auto-verified via CBSE/ICSE/Board/Univ DBs where linked", "page_no": "7, 13"},
            {"doc_name": "OBC / EBC / DNT Caste Certificate", "applicability": "Until paperless DigiLocker linking is active", "notes": "Duly signed by authorized officer", "page_no": "7, 13"},
            {"doc_name": "Valid Income Certificate", "applicability": "Fresh admission only (once for entire course)", "notes": "Issued by competent authority prescribed by State Govt", "page_no": "5, 7-8"},
        ],
        "deadlines": [
            {
                "label": "Suggestive Annual Schedule (also open year-round for Freeship Card)",
                "timeline": "Student registration: 1st April - 30th June; Institute verification: 31st July; State verification: 15th August; DBT payment: before 30th September (portals remain open year-round per Sec 8.2/12.1)",
                "status": "Verify current status",
                "page_no": "7, 9, 14-15",
                "quote": "Opening of Portal for registration by students: 1st April; Closing of Portal for registration: 30th June",
            }
        ],
        "highlights": {
            "total_slots": "Funds-limited scheme (Notional Allocation to States; 30% funds for girls, 5% for PwD, >=25% for Group 4).",
            "income_definition": "Rs. 2.50 lakh/annum (combined student + parents/guardians if employed; parents/guardians if unemployed). Not explicitly defined with IT Act gross clause.",
            "contradiction_alert": "Para 5(vi) (p.3) bars Class XI Higher Secondary / Class XII Multipurpose High School continuous courses, while Para 3(d) Group 4 (p.1) & Para 14.3 (p.10) explicitly include Class XI & XII. Class XI-XII eligibility MUST remain Unknown until resolved.",
        },
    },
    {
        "id": "pm_usp_csss",
        "name": "PM-USP Central Sector Scheme of Scholarship for College and University Students (CSSS)",
        "parent_scheme": "Pradhan Mantri Uchchatar Shiksha Protsahan (PM-USP) Yojana",
        "ministry": "Department of Higher Education, Ministry of Education, Government of India",
        "scheme_type": "Central Sector Scheme",
        "short_description": (
            "Merit-cum-means scholarship (Rs. 12,000-20,000/year) for students above the 80th percentile in "
            "Class XII Board exams with gross family income up to Rs. 4.5 lakh/year pursuing regular degree courses."
        ),
        "full_description": (
            "Central Sector Scheme awarded by the Ministry of Education based on Class XII Board examination results. "
            "Maximum 82,000 fresh scholarships per annum (50% earmarked for girls; Central Reservation Policy: 15% SC, "
            "7.5% ST, 27% OBC, 5% horizontal PwD). Available only for regular degree courses (not distance or Diploma) "
            "in institutions with valid AISHE code."
        ),
        "pdf_filename": "PM_USP_CSSS_Guidelines.pdf",
        "pdf_title": "PM-USP Yojana Guidelines: Central Sector Scheme of Scholarship for College and University Students (2022-23 onwards)",
        "pdf_total_pages": 4,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "PDF states 'Applicable for academic year 2022-23 onwards' (PDF p.1); no end date or subsequent revision confirmed."
        ),
        "official_portal_url": "https://www.scholarships.gov.in",
        "grievance_portal_url": "http://pgportal.gov.in/grievancenew.aspx",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Apply Online on National Scholarships Portal (NSP)",
                "description": "Submit fresh/renewal application online at www.scholarships.gov.in (applications sent directly to Ministry of Education are rejected). Credentials verified via MeitY DigiLocker.",
                "page_no": "2-3",
                "quote": "Applicants under the scheme must apply online in the National Scholarships Portal (www.scholarships.gov.in)... Verification of credentials... are done through DIGILOCKER facility",
            },
            {
                "step_no": 2,
                "title": "Two-Level Online Verification (INO & SNO)",
                "description": "Verified first by Institute Nodal Officer (INO, Aadhaar-authenticated regular employee) and then by State Higher Education Dept / State Nodal Officer (SNO).",
                "page_no": "3-4",
                "quote": "Online applications will be verified at two levels i.e by the Institute, where the student is studying and thereafter by the concerned State Higher Education Department",
            },
            {
                "step_no": 3,
                "title": "Selection List & DBT Disbursement",
                "description": "Selection list displayed on NSP; disbursed directly into student's own savings bank account via DBT (trackable on PFMS 'Know Your Payment').",
                "page_no": "3-4",
                "quote": "Selection list would be generated/displayed on NSP... disbursed directly into the savings bank accounts of the beneficiaries through Direct Benefit Transfer (DBT) mode.",
            },
        ],
        "benefits": [
            {
                "component": "Graduation Level Scholarship (Years 1 to 3)",
                "amount": "Rs. 12,000/- per annum",
                "notes": "For first three years of College and University graduation courses (and years 1-3 of B.Tech/B.Engg).",
                "page_no": "3",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Post-Graduation / 4th & 5th Year Professional/Integrated",
                "amount": "Rs. 20,000/- per annum",
                "notes": "For PG level, 4th & 5th year of 5-year professional/integrated courses, and 4th year of B.Tech/B.Engg (technical courses covered up to graduation level only).",
                "page_no": "3",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Class XII Board credentials & Caste/PwD certificates (via DigiLocker)", "applicability": "All applicants (caste/PwD if applicable)", "notes": "Verified through MeitY DigiLocker facility", "page_no": "3"},
            {"doc_name": "Income Certificate (Gross parental/family income <= Rs. 4.5 lakh)", "applicability": "Fresh applicants only", "notes": "Required only for fresh applicants", "page_no": "2"},
            {"doc_name": "Savings Bank Account in student's own name", "applicability": "Mandatory", "notes": "Required for DBT disbursement", "page_no": "3"},
            {"doc_name": "Exhaustive upload document table", "applicability": "Not specified in the PDF", "notes": "PDF directs to NSP guidelines for detailed upload requirements.", "page_no": "3"},
        ],
        "deadlines": [
            {
                "label": "NSP Portal Timelines",
                "timeline": "Provided on National Scholarships Portal (www.scholarships.gov.in); renewal must be submitted before cut-off",
                "status": "Verify current status",
                "page_no": "3",
                "quote": "National Scholarships Portal (NSP) (www.scholarships.gov.in) will provide the timelines for opening & closing of the portal.",
            }
        ],
        "highlights": {
            "total_slots": "82,000 fresh scholarships/year (50% girls; 15% SC, 7.5% ST, 27% OBC, 5% horizontal PwD; Humanities:Science:Commerce = 3:3:1).",
            "income_definition": "Explicitly GROSS parental/family income up to Rs. 4.5 lakh per annum.",
            "percentile_rule": "Must be above 80th percentile in Class XII Board stream — engine returns Unknown unless user explicitly supplies percentile (never calculated from % marks).",
        },
    },
    {
        "id": "st_post_matric",
        "name": "Post Matric Scholarship for Scheduled Tribe Students (Centrally Sponsored)",
        "parent_scheme": "Post Matric Scholarship (Centrally Sponsored Scheme) for Students Belonging to Scheduled Tribe for Studies in India",
        "ministry": "Ministry of Tribal Affairs (MoTA) / State Governments & UT Administrations",
        "scheme_type": "Centrally Sponsored Scheme (75:25; 90:10 NE/hilly states; 100% UTs w/o legislature)",
        "short_description": (
            "Post-matriculation scholarship (compulsory fees + monthly stipend + disability allowance) for ST "
            "students from Class XI to Ph.D. with gross family income up to Rs. 2.50 lakh/year (excludes 252 Top Class institutes)."
        ),
        "full_description": (
            "Centrally Sponsored Scheme awarded by the student's domicile State/UT for ST students studying in India "
            "from Class XI to Post-Graduation/Ph.D. across Groups I-IV. Students admitted in the 252 Top Class Institutes "
            "covered under MoTA's Central Sector Top Class Scholarship are NOT eligible for ST Post-Matric (since 2021-22) "
            "to prevent duplication."
        ),
        "pdf_filename": "ST_Post_Matric_Scholarship_2022.pdf",
        "pdf_title": "Post Matric Scholarship (Centrally Sponsored Scheme) for Students Belonging to Scheduled Tribe (Applicable from 01-04-2022)",
        "pdf_total_pages": 19,
        "document_currency_status": "Verify current status",
        "document_currency_note": (
            "Cover states 'APPLICABLE FROM 01-04-2022' (PDF p.1); no end date or subsequent amendment confirmed."
        ),
        "official_portal_url": "https://dbttribal.gov.in",
        "grievance_portal_url": "Not specified in the PDF (State/UT Helpdesk & Grievance Redressal mechanism)",
        "application_procedure": [
            {
                "step_no": 1,
                "title": "Register on Domicile State Portal or NSP",
                "description": "Students apply to their domicile State/UT portal (or NSP if State has no own portal) even if studying outside the domicile State. Non-Govt institutes must be empanelled by the State.",
                "page_no": "8-10",
                "quote": "Candidates belonging to one State (Domicile State) but studying in other State will be awarded scholarships by the State to which they belong (domicile State)",
            },
            {
                "step_no": 2,
                "title": "Upload Required Documents & Aadhaar-Linked Bank Details",
                "description": "Upload Aadhaar, Domicile, ST Certificate, Income Certificate (from competent authority; self-declarations not allowed), marksheets, photo, and Aadhaar-linked Schedule Bank account details.",
                "page_no": "10, 12",
                "quote": "The account should be held in the name of the student and linked with Aadhar and Mobile number to ensure timely DBT payment.",
            },
            {
                "step_no": 3,
                "title": "3-Level Verification (INO -> District/State -> Ministry)",
                "description": "Institute Nodal Officer (1st level) verifies physical/uploaded documents; District/State Nodal Officer (2nd/3rd level) verifies eligibility; rectify promptly if marked defective.",
                "page_no": "10-12",
                "quote": "primary role of the Institute Nodal officer is 1st Level verification... primary role of District/ State Nodal officer is to verify the documents at second/third Level.",
            },
            {
                "step_no": 4,
                "title": "DBT Disbursement into Student Bank Account",
                "description": "Scholarship transferred via DBT/AePS directly to student's Aadhaar-linked bank account (or fee to Institute as decided by State).",
                "page_no": "9, 16",
                "quote": "transfer scholarship to the students by DBT mode preferably using the Aadhar Enabled Payment System.",
            },
        ],
        "benefits": [
            {
                "component": "Compulsory Non-Refundable Course Fees",
                "amount": "Decided by State Fee Fixation Committee (Private sector GoI ceiling: Rs. 2.50 lakh/yr Engg; Rs. 6.00 lakh/yr MBBS/MS/MD; Rs. 1.00 lakh/yr other courses)",
                "notes": "States may provide additional support above GoI ceiling.",
                "page_no": "6",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Monthly Stipend (Max 10 months/year)",
                "amount": "Group I (Prof Degree/PG/MPhil/PhD): Rs. 1,200/mo Hosteller, Rs. 550/mo Day; Group II (Non-prof Degree/PG): Rs. 820/mo Hosteller, Rs. 530/mo Day; Group III (ITI/Vocational/3-yr Poly): Rs. 570/mo Hosteller, Rs. 300/mo Day; Group IV (Class XI-XII non-degree): Rs. 380/mo Hosteller, Rs. 230/mo Day",
                "notes": "Incentive stipend; approved group accommodation of >=5 students can be treated as deemed hostel.",
                "page_no": "7-8, 13",
                "verification_status": "Pending Admin Verification",
            },
            {
                "component": "Additional Disability Allowance",
                "amount": "Rs. 800/- per month (Rs. 9,600/yr) for Hosteller; Rs. 600/- per month (Rs. 7,200/yr) for Day Scholar",
                "notes": "Also applies to leprosy-cured, sickle cell anemia, and thalassemia students.",
                "page_no": "8",
                "verification_status": "Pending Admin Verification",
            },
        ],
        "required_documents": [
            {"doc_name": "Aadhaar Number", "applicability": "All applicants", "notes": "Linked with bank account and mobile", "page_no": "3, 12"},
            {"doc_name": "Domicile Certificate", "applicability": "All applicants", "notes": "Domicile State awards scholarship", "page_no": "3, 12"},
            {"doc_name": "ST Certificate", "applicability": "All applicants", "notes": "Issued by competent authority of State/UT", "page_no": "12"},
            {"doc_name": "Family Income Certificate", "applicability": "Fresh admission (valid for entire course)", "notes": "Self-declarations/affidavits NOT acceptable; issued by State/UT competent authority", "page_no": "5, 12"},
            {"doc_name": "Certificates, diploma, degree of all exams passed & Last qualified marks", "applicability": "All applicants", "notes": "% or equivalent % for CGPA/OGPA", "page_no": "12"},
            {"doc_name": "Disability Certificate", "applicability": "If applicable (Divyangjan / sickle cell / thalassemia / leprosy-cured)", "notes": "Certified by competent medical authority of State/UT", "page_no": "8, 12"},
            {"doc_name": "Passport size photograph & Active Schedule Bank account", "applicability": "All applicants", "notes": "Bank account in student's name linked with Aadhaar & mobile", "page_no": "3, 10, 12"},
        ],
        "deadlines": [
            {
                "label": "Suggestive Annual Timeline",
                "timeline": "Registration (Fresh & Renewal): 1 April - 30th September; Institute verification: 30th Oct; State verification: 15th Nov (Renewal 30th Oct); Disbursement: 31st Dec (Renewal 15th Nov)",
                "status": "Verify current status",
                "page_no": "15",
                "quote": "Registration for Students: 1 April - 30th September... The above-mentioned timelines are only suggestive.",
            }
        ],
        "highlights": {
            "total_slots": "Open to all eligible ST students within State/UT guidelines.",
            "income_definition": "Explicitly GROSS income from all sources (without IT Act exemptions/deductions) <= Rs. 2,50,000/annum; orphan exempt.",
            "exclusions": "Students in the 252 Top Class Institutes (ST National Scholarship) are NOT eligible for ST Post-Matric; excludes pursuing different stream at same/completed stage.",
        },
    },
]


# ALL rules start with verified=0 (verified: False) per explicit user instruction.
ELIGIBILITY_RULES = [
    # 1. ST National Fellowship
    {
        "id": "st_nf_community",
        "scheme_id": "st_national_fellowship",
        "rule_key": "community",
        "condition_label": "Scheduled Tribe (ST) Category",
        "rule_type": "community_in",
        "rule_params": {"allowed": ["ST"]},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "4",
        "section_ref": "Part-A, Para 1 & 2",
        "supporting_quote": "Fellowship under the Scheme will be for pursuing MPhil, Ph.D by those ST students who have passed the Post-graduation/Master Degree examination.",
    },
    {
        "id": "st_nf_education",
        "scheme_id": "st_national_fellowship",
        "rule_key": "education_level",
        "condition_label": "Post-Graduation Passed & Admitted to M.Phil. / Ph.D.",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["mphil", "phd", "mphil_phd"]},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "5",
        "section_ref": "Part-A, Para 2.1",
        "supporting_quote": "M. Phil / M. Phil + Ph D / Ph. D: Post-Graduation and should have taken admission in the universities covered under the category, as mentioned at 2.4 below.",
    },
    {
        "id": "st_nf_marks",
        "scheme_id": "st_national_fellowship",
        "rule_key": "marks_percentage",
        "condition_label": "Minimum 55% Marks in Post-Graduation",
        "rule_type": "min_marks",
        "rule_params": {"min_marks": 55.0, "exam_stage": "post_graduation"},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "5",
        "section_ref": "Part-A, Para 2.1",
        "supporting_quote": "(ii). The candidates should have minimum 55% marks at the final examination/grading at PG level.",
    },
    {
        "id": "st_nf_age",
        "scheme_id": "st_national_fellowship",
        "rule_key": "age",
        "condition_label": "Maximum Age 36 Years (as on 1st July)",
        "rule_type": "max_age",
        "rule_params": {"max_age": 36, "cutoff_note": "as on first day of July of relevant award year"},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "5",
        "section_ref": "Part-A, Para 2.3",
        "supporting_quote": "Maximum 36 years, as on first day of July of the relevant year of the award of scholarship.",
    },
    {
        "id": "st_nf_income",
        "scheme_id": "st_national_fellowship",
        "rule_key": "income",
        "condition_label": "Income Criteria (No Income Limit)",
        "rule_type": "no_income_limit",
        "rule_params": {},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "5",
        "section_ref": "Part-A, Para 2.2",
        "supporting_quote": "There is no income criteria for eligibility in respect of this scholarship.",
    },
    {
        "id": "st_nf_study_mode",
        "scheme_id": "st_national_fellowship",
        "rule_key": "study_mode",
        "condition_label": "Regular and Full-Time Study Mode",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "5",
        "section_ref": "Part-A, Para 2.4",
        "supporting_quote": "Eligible students can take admission for regular and full time M. Phil/Ph.D courses in the following categories of University / Academic Institutes",
    },
    {
        "id": "st_nf_other_scholarship",
        "scheme_id": "st_national_fellowship",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Union/State Fellowship or Scholarship",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "8",
        "section_ref": "Part-A, Para 2.6.1 Note 1",
        "supporting_quote": "The research scholars considered eligible for the fellowship under the scheme shall not be eligible for any other fellowship/scholarship of the Union or State Government for the same study.",
    },

    # 2. ST National Scholarship (Top Class)
    {
        "id": "st_ns_community",
        "scheme_id": "st_national_scholarship",
        "rule_key": "community",
        "condition_label": "Scheduled Tribe (ST) Category",
        "rule_type": "community_in",
        "rule_params": {"allowed": ["ST"]},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "17",
        "section_ref": "Part-B, Para 2.1",
        "supporting_quote": "ST students who have secured admission in the notified Institutions and courses approved by the Ministry will be eligible for the scholarship under the scheme.",
    },
    {
        "id": "st_ns_education",
        "scheme_id": "st_national_scholarship",
        "rule_key": "education_level",
        "condition_label": "Graduate or Post-Graduate Level Course",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["undergraduate", "postgraduate"]},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "17",
        "section_ref": "Part-B, Para 2.1",
        "supporting_quote": "Graduate level / Post Graduate level: ST students who have secured admission in the notified Institutions and courses approved by the Ministry",
    },
    {
        "id": "st_ns_income",
        "scheme_id": "st_national_scholarship",
        "rule_key": "income",
        "condition_label": "Gross Family Income <= Rs. 6,00,000/annum (Orphan Exempt)",
        "rule_type": "max_income",
        "rule_params": {"max_income": 600000, "requires_gross": True, "orphan_exempt": True},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "17-18",
        "section_ref": "Part-B, Para 2.2 & Note 1",
        "supporting_quote": "The total family income of the student to be eligible for this scholarship from all sources should not exceed Rs.6.0 lakh per annum... Income means gross income including income from all sources... The deductions and exemption available in the Income Tax Act u/s 10, Section 80 or any other section will not be available",
    },
    {
        "id": "st_ns_study_mode",
        "scheme_id": "st_national_scholarship",
        "rule_key": "study_mode",
        "condition_label": "Full-Time In-Campus Course (Min 1 Year Duration)",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "24",
        "section_ref": "Annexure-I Footer",
        "supporting_quote": "ALL COURSES SHOULD BE FULL TIME COURSES IN CAMPUS WITH DURATION OF MINIMUM 1 YEAR",
    },
    {
        "id": "st_ns_institute",
        "scheme_id": "st_national_scholarship",
        "rule_key": "notified_institute_st",
        "condition_label": "Admitted on Merit to ST 252 Notified Institutes (Not Management Quota)",
        "rule_type": "institute_list_ref",
        "rule_params": {"list_source": "st_top_class_252"},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "18",
        "section_ref": "Part-B, Para 2.3 & 2.4",
        "supporting_quote": "The present list of 252 notified Institution is given at Annexure- I... However, students admitted in Management quota in a private Institute will not be entitled to scholarship.",
    },
    {
        "id": "st_ns_other_scholarship",
        "scheme_id": "st_national_scholarship",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Centre/State Scholarship",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "ST_National_Fellowship_and_Scholarship_2021-26.pdf",
        "pdf_page": "17",
        "section_ref": "Part-B, Para 2.1 Note 1",
        "supporting_quote": "Students availing this scholarship are not eligible to claim benefit of any other scholarship scheme of the Centre/ State Govt. for the same study.",
    },

    # 3. PwD Pre-Matric
    {
        "id": "pwd_pre_nationality",
        "scheme_id": "pwd_pre_matric",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(i)",
        "supporting_quote": "The scholarships are open only to Indian nationals.",
    },
    {
        "id": "pwd_pre_disability",
        "scheme_id": "pwd_pre_matric",
        "rule_key": "disability",
        "condition_label": "Benchmark Disability (>= 40% Disability)",
        "rule_type": "min_disability",
        "rule_params": {"min_disability_pct": 40},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(ii)",
        "supporting_quote": "All the components of scholarships are open to students with benchmark disability i.e. 40% or more disability as defined in 'Rights of Persons with Disabilities Act, 2016",
    },
    {
        "id": "pwd_pre_education",
        "scheme_id": "pwd_pre_matric",
        "rule_key": "education_level",
        "condition_label": "Studying in Class IX or Class X",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["class_9_10"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "7",
        "section_ref": "Para 4.1",
        "supporting_quote": "The candidate should be a regular, full time student studying in classes IX or X in a Government school or in a school recognized by the Govt. or by a Central/State Board of Secondary Education.",
    },
    {
        "id": "pwd_pre_study_mode",
        "scheme_id": "pwd_pre_matric",
        "rule_key": "study_mode",
        "condition_label": "Regular, Full-Time School Student",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "7",
        "section_ref": "Para 4.1",
        "supporting_quote": "The candidate should be a regular, full time student studying in classes IX or X",
    },
    {
        "id": "pwd_pre_income",
        "scheme_id": "pwd_pre_matric",
        "rule_key": "income",
        "condition_label": "Parental Annual Income <= Rs. 2,50,000",
        "rule_type": "max_income",
        "rule_params": {"max_income": 250000, "requires_gross": False, "orphan_exempt": False},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6",
        "section_ref": "Para 3 Table Sr. 1",
        "supporting_quote": "Pre-Matric | IX and X | 25,000 | Rs. 2.5 lakh | 50%",
    },
    {
        "id": "pwd_pre_other_scholarship",
        "scheme_id": "pwd_pre_matric",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Scholarship/Stipend",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(vi)",
        "supporting_quote": "A scholarship holder under this scheme will not avail any other scholarship/stipend.",
    },

    # 4. PwD Post-Matric
    {
        "id": "pwd_post_nationality",
        "scheme_id": "pwd_post_matric",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(i)",
        "supporting_quote": "The scholarships are open only to Indian nationals.",
    },
    {
        "id": "pwd_post_disability",
        "scheme_id": "pwd_post_matric",
        "rule_key": "disability",
        "condition_label": "Benchmark Disability (>= 40% Disability)",
        "rule_type": "min_disability",
        "rule_params": {"min_disability_pct": 40},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(ii)",
        "supporting_quote": "open to students with benchmark disability i.e. 40% or more disability as defined in 'Rights of Persons with Disabilities Act, 2016",
    },
    {
        "id": "pwd_post_education",
        "scheme_id": "pwd_post_matric",
        "rule_key": "education_level",
        "condition_label": "Class XI to Master's Degree / Diploma / Certificate",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["class_11_12", "diploma_iti", "undergraduate", "postgraduate"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6-7",
        "section_ref": "Para 3 & 5(a)",
        "supporting_quote": "XI, XII, Post-matriculation Diploma/ Certificates, Bachelor's Degree or Diploma in India, Master's Degree/ Diploma from any University recognized by UGC/AICTE.",
    },
    {
        "id": "pwd_post_income",
        "scheme_id": "pwd_post_matric",
        "rule_key": "income",
        "condition_label": "Parental (or Combined if Employed) Income <= Rs. 2,50,000/annum",
        "rule_type": "max_income",
        "rule_params": {"max_income": 250000, "requires_gross": False, "orphan_exempt": False},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6, 8",
        "section_ref": "Para 3 Table Sr. 2 & Para 5(a)(v)",
        "supporting_quote": "Post-Matric ... Rs. 2.5 lakh ... Employed students whose income combined with the income of their parents/guardian does not exceed the maximum prescribed income ceiling are eligible",
    },
    {
        "id": "pwd_post_study_mode",
        "scheme_id": "pwd_post_matric",
        "rule_key": "study_mode",
        "condition_label": "Regular or Correspondence/Distance Course",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time", "distance_correspondence"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "8",
        "section_ref": "Para 5(a)(iv)",
        "supporting_quote": "Students who pursue their studies through correspondence courses are also eligible. The term correspondence includes distance and continuing education.",
    },
    {
        "id": "pwd_post_other_scholarship",
        "scheme_id": "pwd_post_matric",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Scholarship/Stipend",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(vi)",
        "supporting_quote": "A scholarship holder under this scheme will not avail any other scholarship/stipend.",
    },

    # 5. PwD Top Class Education
    {
        "id": "pwd_tc_nationality",
        "scheme_id": "pwd_top_class",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(i)",
        "supporting_quote": "The scholarships are open only to Indian nationals.",
    },
    {
        "id": "pwd_tc_disability",
        "scheme_id": "pwd_top_class",
        "rule_key": "disability",
        "condition_label": "Benchmark Disability (>= 40% Disability)",
        "rule_type": "min_disability",
        "rule_params": {"min_disability_pct": 40},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(ii)",
        "supporting_quote": "open to students with benchmark disability i.e. 40% or more disability as defined in 'Rights of Persons with Disabilities Act, 2016",
    },
    {
        "id": "pwd_tc_education",
        "scheme_id": "pwd_top_class",
        "rule_key": "education_level",
        "condition_label": "Graduate or Post-Graduate Degree/Diploma",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["undergraduate", "postgraduate", "pg_diploma"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "9",
        "section_ref": "Para 6.1",
        "supporting_quote": "This is admissible only for pursuing Graduate and Post graduate Degree/Diploma courses in Institutes of Excellence in Education as notified by the Department.",
    },
    {
        "id": "pwd_tc_study_mode",
        "scheme_id": "pwd_top_class",
        "rule_key": "study_mode",
        "condition_label": "Regular Full-Time Only (Not Distance/Part-Time/Weekend)",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "9",
        "section_ref": "Para 6.1",
        "supporting_quote": "Scholarship under this scheme shall not be admissible for pursuing distance-learning/part-time/week-end courses under any stream.",
    },
    {
        "id": "pwd_tc_income",
        "scheme_id": "pwd_top_class",
        "rule_key": "income",
        "condition_label": "Parental Annual Income <= Rs. 8,00,000",
        "rule_type": "max_income",
        "rule_params": {"max_income": 800000, "requires_gross": False, "orphan_exempt": False},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6",
        "section_ref": "Para 3 Table Sr. 3",
        "supporting_quote": "Top Class Education | Graduate and Post-graduate Degree/ Diploma in institutes notified by DEPwD | 300 | Rs. 8 lakh | 50%",
    },
    {
        "id": "pwd_tc_institute",
        "scheme_id": "pwd_top_class",
        "rule_key": "notified_institute_depwd",
        "condition_label": "Enrolled in DEPwD Notified Institute of Excellence (Annexure-I)",
        "rule_type": "institute_list_ref",
        "rule_params": {"list_source": "depwd_top_class_375"},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "9, 33-61",
        "section_ref": "Para 6.1 & Annexure-I",
        "supporting_quote": "The list of such Premier Institutions covered under the Scheme is at Annexure- I.",
    },
    {
        "id": "pwd_tc_other_scholarship",
        "scheme_id": "pwd_top_class",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Scholarship/Stipend",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(vi)",
        "supporting_quote": "A scholarship holder under this scheme will not avail any other scholarship/stipend.",
    },

    # 6. PwD National Fellowship (NFPwD)
    {
        "id": "pwd_nf_nationality",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(i)",
        "supporting_quote": "The scholarships are open only to Indian nationals.",
    },
    {
        "id": "pwd_nf_disability",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "disability",
        "condition_label": "Benchmark Disability (>= 40% Disability)",
        "rule_type": "min_disability",
        "rule_params": {"min_disability_pct": 40},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "14",
        "section_ref": "Para 12.4(i)",
        "supporting_quote": "Fellowship is open to students with benchmark disability (i.e 40% or more disability) as defined in 'Rights of Persons with Disabilities Act, 2016",
    },
    {
        "id": "pwd_nf_education",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "education_level",
        "condition_label": "Regular Full-Time M.Phil. (UGC-allowed) / Ph.D.",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["mphil", "phd", "mphil_phd"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5, 13-14",
        "section_ref": "Para 12.1 & 12.4(iii)",
        "supporting_quote": "Fellowships shall be awarded to candidates for pursuing regular and full time M. Phil./Ph. D courses in Universities/Research Institutions",
    },
    {
        "id": "pwd_nf_study_mode",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "study_mode",
        "condition_label": "Regular and Full-Time Research Mode",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "14",
        "section_ref": "Para 12.4(iii)",
        "supporting_quote": "Fellowships shall be awarded to candidates for pursuing regular and full time M. Phil./Ph. D courses",
    },
    {
        "id": "pwd_nf_income",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "income",
        "condition_label": "Income Criteria (No Income Ceiling)",
        "rule_type": "no_income_limit",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6",
        "section_ref": "Para 3 Table Sr. 5",
        "supporting_quote": "National Fellowship | M. Phil. / PhD in Indian universities | 200+ ongoing cases | No income ceiling",
    },
    {
        "id": "pwd_nf_net",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "net_qualified",
        "condition_label": "UGC-NET or UGC-CSIR NET Qualified (Applied JRF+NET, Qualified NET)",
        "rule_type": "boolean_field",
        "rule_params": {"field": "net_qualified"},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "16",
        "section_ref": "Para 12.6(ii)",
        "supporting_quote": "The merit list will be prepared by NTA on all India basis from amongst the eligible candidates belonging to the category of 'benchmark disability' who apply for both- JRF and NET, but qualify for NET only.",
    },
    {
        "id": "pwd_nf_employment",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "not_govt_univ_employee",
        "condition_label": "Not an Employee of University/College/Govt (Even on Study Leave)",
        "rule_type": "not_employed",
        "rule_params": {"strict_note": "Excludes employees of University/College/Educational Institution/Central/State/UT Govt"},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "15",
        "section_ref": "Para 12.4(xi)",
        "supporting_quote": "Employees of any University/ College/ Educational Institution/ Central/ State/ UT Government shall be excluded from availing Fellowship, even if they are on Study Leave or Extra Ordinary Leave",
    },
    {
        "id": "pwd_nf_other_scholarship",
        "scheme_id": "pwd_national_fellowship",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Fellowship/Scholarship/Salary",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "14",
        "section_ref": "Para 12.4(ii) & (iv)",
        "supporting_quote": "Fellowship holder under this scheme will not avail any other scholarship/stipend... shall not accept any other fellowship/scholarship or hold any appointment, paid or otherwise",
    },

    # 7. PwD National Overseas Scholarship (NOS)
    {
        "id": "pwd_nos_nationality",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(i)",
        "supporting_quote": "The scholarships are open only to Indian nationals.",
    },
    {
        "id": "pwd_nos_disability",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "disability",
        "condition_label": "Benchmark Disability (>= 40% Disability)",
        "rule_type": "min_disability",
        "rule_params": {"min_disability_pct": 40},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "5",
        "section_ref": "Para 2(ii)",
        "supporting_quote": "open to students with benchmark disability i.e. 40% or more disability as defined in 'Rights of Persons with Disabilities Act, 2016",
    },
    {
        "id": "pwd_nos_age",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "age",
        "condition_label": "Below 35 Years (as on 1st April of Selection Year)",
        "rule_type": "max_age",
        "rule_params": {"max_age": 34, "strict_below": 35, "cutoff_note": "Below 35 years as on 1st day of April for selection year"},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "18",
        "section_ref": "Para 13.3(i)",
        "supporting_quote": "Below 35 (Thirty -Five) years as on 1st day of April for selection year.",
    },
    {
        "id": "pwd_nos_education",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "education_level",
        "condition_label": "Master's Degree or Ph.D. Abroad (No Diploma/PG Diploma/Certificate)",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["postgraduate", "phd"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "17",
        "section_ref": "Para 13.1",
        "supporting_quote": "To provide financial assistance to students with benchmark disabilities for pursuing Master's Degree course and Ph.D. Note: No Diploma, Post Graduate Diploma, Certificate course, and such similar courses are covered",
    },
    {
        "id": "pwd_nos_marks",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "marks_percentage",
        "condition_label": "Minimum 55% Marks in Qualifying Bachelor's / Master's Degree",
        "rule_type": "min_marks",
        "rule_params": {"min_marks": 55.0, "exam_stage": "bachelor_or_master"},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "18",
        "section_ref": "Para 13.2(i)-(ii)",
        "supporting_quote": "For Ph.D. - Fifty five per cent (55%) marks or equivalent grade in relevant Master's Degree. For Masters' Degree: - Fifty five per cent (55%) marks or equivalent grade in relevant Bachelor's Degree.",
    },
    {
        "id": "pwd_nos_income",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "income",
        "condition_label": "Parental Annual Income <= Rs. 8,00,000",
        "rule_type": "max_income",
        "rule_params": {"max_income": 800000, "requires_gross": False, "orphan_exempt": False},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6",
        "section_ref": "Para 3 Table Sr. 4",
        "supporting_quote": "National Overseas | Master Degree and PhD in foreign universities/ institutes | 20 + ongoing cases | Rs. 8 lakh | 30%",
    },
    {
        "id": "pwd_nos_offer",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "foreign_qs500_offer",
        "condition_label": "Admission Offer from Top-500 QS Ranked Foreign University",
        "rule_type": "boolean_field",
        "rule_params": {"field": "foreign_qs500_offer"},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "18",
        "section_ref": "Para 13.2(vii)",
        "supporting_quote": "Candidates having an unconditional offer letter or conditional offer letter of admission compatible to the guidelines from top 500 ranked foreign Institutes/Universities as per the latest available QS rankings.",
    },
    {
        "id": "pwd_nos_other_scholarship",
        "scheme_id": "pwd_national_overseas",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Scholarship",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "22",
        "section_ref": "Para 13.7(vii)",
        "supporting_quote": "The candidate has to give an undertaking that he/she is not in receipt of any scholarship from any government /other organization including University/College for the course",
    },

    # 8. PwD Free Coaching
    {
        "id": "pwd_fc_nationality",
        "scheme_id": "pwd_free_coaching",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "28",
        "section_ref": "Para 14.7(i)",
        "supporting_quote": "The scheme is only for Indian nationals.",
    },
    {
        "id": "pwd_fc_disability",
        "scheme_id": "pwd_free_coaching",
        "rule_key": "disability",
        "condition_label": "Benchmark Disability (>= 40% Disability) + Mandatory UDID",
        "rule_type": "min_disability",
        "rule_params": {"min_disability_pct": 40},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "28",
        "section_ref": "Para 14.7(ii) & (iv)",
        "supporting_quote": "open to students with benchmark disability i.e. 40% or more disability... Unique Disability ID (UDID) number or UDID Enrolment number with disability certificate is mandatory.",
    },
    {
        "id": "pwd_fc_income",
        "scheme_id": "pwd_free_coaching",
        "rule_key": "income",
        "condition_label": "Parental Income Limit (Rs. 8 lakh in Summary Table; Unverified in Sec 14.7)",
        "rule_type": "unverified_table_only",
        "rule_params": {"table_ceiling": 800000},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "6, 27-28",
        "section_ref": "Para 3 Table Sr. 6 vs Para 14.6(viii) & 14.7",
        "supporting_quote": "Para 3 Table: Free Coaching ... Rs. 8 lakh. Para 14.6(viii): check the credentials relating to educational, UDID card/disability certificate, income etc. However, Para 14.7 Eligibility Criteria does not state the Rs. 8 lakh limit.",
        "is_contradictory": 1,
        "contradiction_note": "Instruction 8: Leave the Rs. 8 lakh condition as Unknown until verified from an authoritative source beyond the summary table.",
    },
    {
        "id": "pwd_fc_education",
        "scheme_id": "pwd_free_coaching",
        "rule_key": "education_level",
        "condition_label": "Class XII (Passed/Studying) for 12th-Level Exams or Bachelor's (Completed/Final Year) for Grad-Level Exams",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["class_11_12", "undergraduate", "postgraduate", "coaching_aspirant"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "28",
        "section_ref": "Para 14.7(vii)-(viii)",
        "supporting_quote": "For the competitive exams for which qualifying exam is class XII, benefits under the scheme will be available to a candidate only if the candidate has passed class XII or is studying in class XII... for which the qualifying exam is at bachelor level, only students/candidates having completed the bachelor level course or studying in the final year",
    },
    {
        "id": "pwd_fc_study_mode",
        "scheme_id": "pwd_free_coaching",
        "rule_key": "study_mode",
        "condition_label": "Physical Coaching Only (Online Coaching Not Supported)",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "26, 30",
        "section_ref": "Para 14.2 Note & 14.9",
        "supporting_quote": "Note: Online coaching shall not be supported under the scheme... A minimum physical coaching of 16 hours per week will be mandatory",
    },
    {
        "id": "pwd_fc_other_scholarship",
        "scheme_id": "pwd_free_coaching",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Centre/State Coaching Scheme",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "DEPwD_Scholarships_Students_with_Disabilities_2024.pdf",
        "pdf_page": "29",
        "section_ref": "Para 14.7(ix)",
        "supporting_quote": "The candidate shall be precluded from availing benefits under any other coaching scheme of the Centre or State government and will be required to provide a declaration to this effect.",
    },

    # 9. OBC, EBC and DNT Post-Matric
    {
        "id": "obc_nationality",
        "scheme_id": "obc_ebc_dnt_post_matric",
        "rule_key": "nationality",
        "condition_label": "Indian National",
        "rule_type": "nationality_in",
        "rule_params": {"allowed": ["Indian"]},
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_page": "3",
        "section_ref": "Para 5(i)",
        "supporting_quote": "The scholarships will be open to Indian nationals belonging to OBCs, EBCs and DNTs, as notified by the Central Govt./State Govt./ UT Admin.",
    },
    {
        "id": "obc_community",
        "scheme_id": "obc_ebc_dnt_post_matric",
        "rule_key": "community",
        "condition_label": "OBC, EBC, or DNT Category (Notified for Domicile State/UT)",
        "rule_type": "community_in",
        "rule_params": {"allowed": ["OBC", "EBC", "DNT"]},
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_page": "3",
        "section_ref": "Para 5(i) & (iii)",
        "supporting_quote": "Only those candidates who belong to OBCs/EBCs/DNTs so specified in relation to the State/UT to which the applicant actually belongs, i.e. permanently settled",
    },
    {
        "id": "obc_income",
        "scheme_id": "obc_ebc_dnt_post_matric",
        "rule_key": "income",
        "condition_label": "Annual Family / Combined Income <= Rs. 2,50,000",
        "rule_type": "max_income",
        "rule_params": {"max_income": 250000, "requires_gross": False, "orphan_exempt": False},
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_page": "4-5",
        "section_ref": "Para 5(xiv)-(xv) & 6.1",
        "supporting_quote": "Employed students whose income combined with the income of their parents/ guardians does not exceed Rs. 2.50 lakh per annum... Unemployed students whose parents/guardians income from all sources does not exceed Rs. 2.50 lakh per annum",
    },
    {
        "id": "obc_education",
        "scheme_id": "obc_ebc_dnt_post_matric",
        "rule_key": "education_level",
        "condition_label": "Post-Matriculation Courses (Class XI-XII Flagged Unknown Due to Contradiction)",
        "rule_type": "obc_education_with_xi_xii_conflict",
        "rule_params": {
            "allowed_clear": ["diploma_iti", "undergraduate", "postgraduate", "pg_diploma", "mphil", "phd"],
            "ambiguous_conflict": ["class_11_12"],
        },
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_page": "1, 3, 10",
        "section_ref": "Para 3(d) Group 4 vs Para 5(vi)",
        "supporting_quote": "Para 3(d): 'Group 4... Senior secondary certificate (class XI and XII )'. Contradiction at Para 5(vi) (p.3): 'Students studying in XI Class of the Higher Secondary School courses or the XII class of the Multipurpose High School will not be eligible for it being a continuous school course.'",
        "is_contradictory": 1,
        "contradiction_note": "Instruction 4: Leave eligibility of Class XI-XII students as Unknown until contradiction between para 5(vi) and Group 4 is resolved.",
    },
    {
        "id": "obc_study_mode",
        "scheme_id": "obc_ebc_dnt_post_matric",
        "rule_key": "study_mode",
        "condition_label": "Regular or Correspondence/Online (Central/State Universities Only)",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time", "distance_correspondence"]},
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_page": "4",
        "section_ref": "Para 5(ix)",
        "supporting_quote": "Students, who pursue their studies through correspondence/online courses, are also eligible. The term correspondence includes distant and continuous education for courses in Central/ State Universities only.",
    },
    {
        "id": "obc_other_scholarship",
        "scheme_id": "obc_ebc_dnt_post_matric",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Holding Any Other Scholarship/Stipend",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "OBC_EBC_DNT_Post_Matric_Scholarship.pdf",
        "pdf_page": "4",
        "section_ref": "Para 5(xi)",
        "supporting_quote": "A scholarship holder under this Scheme will not hold any other scholarship/ stipend.",
    },

    # 10. PM-USP CSSS
    {
        "id": "pmusp_percentile",
        "scheme_id": "pm_usp_csss",
        "rule_key": "class_12_percentile",
        "condition_label": "Above 80th Percentile in Class XII Board Stream",
        "rule_type": "min_percentile",
        "rule_params": {"min_percentile": 80.0, "strict_greater": True},
        "pdf_filename": "PM_USP_CSSS_Guidelines.pdf",
        "pdf_page": "1",
        "section_ref": "Para 4(i)",
        "supporting_quote": "Students who are above 80th percentile of successful candidates in the relevant stream from the respective Board of Examination in Class XII of 10+2 pattern or equivalent",
        "contradiction_note": "Instruction 6: Return Unknown unless user provides the required percentile information. Do not calculate from marks alone.",
    },
    {
        "id": "pmusp_income",
        "scheme_id": "pm_usp_csss",
        "rule_key": "income",
        "condition_label": "Gross Parental/Family Income <= Rs. 4,50,000/annum",
        "rule_type": "max_income",
        "rule_params": {"max_income": 450000, "requires_gross": True, "orphan_exempt": False},
        "pdf_filename": "PM_USP_CSSS_Guidelines.pdf",
        "pdf_page": "2",
        "section_ref": "Para 4(v)",
        "supporting_quote": "Students with gross parental/family income upto ₹ 4.5 lakh per annum are eligible for scholarship under the scheme. Income certificate will be required only for the fresh applicants;",
    },
    {
        "id": "pmusp_education",
        "scheme_id": "pm_usp_csss",
        "rule_key": "education_level",
        "condition_label": "Pursuing Graduate or Post-Graduate Degree (Not Diploma)",
        "rule_type": "education_in",
        "rule_params": {"allowed": ["undergraduate", "postgraduate"]},
        "pdf_filename": "PM_USP_CSSS_Guidelines.pdf",
        "pdf_page": "1-2",
        "section_ref": "Para 2 & 4(ii)",
        "supporting_quote": "provided for pursuing graduate / postgraduate degree in colleges and universities... Pursuing regular degree courses and not correspondence or distance mode or pursuing Diploma courses",
    },
    {
        "id": "pmusp_study_mode",
        "scheme_id": "pm_usp_csss",
        "rule_key": "study_mode",
        "condition_label": "Regular Degree Course Only (No Correspondence/Distance/Diploma)",
        "rule_type": "study_mode_in",
        "rule_params": {"allowed": ["regular_full_time"]},
        "pdf_filename": "PM_USP_CSSS_Guidelines.pdf",
        "pdf_page": "2",
        "section_ref": "Para 4(ii)",
        "supporting_quote": "Pursuing regular degree courses and not correspondence or distance mode or pursuing Diploma courses;",
    },
    {
        "id": "pmusp_other_scholarship",
        "scheme_id": "pm_usp_csss",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Availing Any Other Merit/State Scholarship or Fee Waiver",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "PM_USP_CSSS_Guidelines.pdf",
        "pdf_page": "2",
        "section_ref": "Para 4(iv)",
        "supporting_quote": "Not availing benefit of any other merit scholarship schemes, State run scholarship schemes, fee waiver, reimbursement scheme.",
    },

    # 11. ST Post-Matric
    {
        "id": "st_pm_community",
        "scheme_id": "st_post_matric",
        "rule_key": "community",
        "condition_label": "Scheduled Tribe (ST) Belonging to Domicile State/UT",
        "rule_type": "community_in",
        "rule_params": {"allowed": ["ST"]},
        "pdf_filename": "ST_Post_Matric_Scholarship_2022.pdf",
        "pdf_page": "3",
        "section_ref": "Para 3.2(a)",
        "supporting_quote": "The student should belong to Scheduled Tribe so specified in relation to the State/Union Territory to which he/she actually belongs (Domicile State).",
    },
    {
        "id": "st_pm_education",
        "scheme_id": "st_post_matric",
        "rule_key": "education_level",
        "condition_label": "Matriculation Passed; Pursuing Class XI to Ph.D. (Excludes 252 Top Class Institutes)",
        "rule_type": "education_in",
        "rule_params": {
            "allowed": ["class_11_12", "diploma_iti", "undergraduate", "postgraduate", "pg_diploma", "mphil", "phd"],
            "exclude_top_class_st": True,
        },
        "pdf_filename": "ST_Post_Matric_Scholarship_2022.pdf",
        "pdf_page": "3-4",
        "section_ref": "Para 3.2(b), (f) & Note 1",
        "supporting_quote": "Student should have passed the Matriculation or Higher Secondary or any higher examination... To avoid duplicity, students pursuing courses in such [252 Top Class] Institutes will not be entitled for benefit under Post Matric Scholarship.",
    },
    {
        "id": "st_pm_income",
        "scheme_id": "st_post_matric",
        "rule_key": "income",
        "condition_label": "Gross Family Income <= Rs. 2,50,000/annum (Orphan Exempt)",
        "rule_type": "max_income",
        "rule_params": {"max_income": 250000, "requires_gross": True, "orphan_exempt": True},
        "pdf_filename": "ST_Post_Matric_Scholarship_2022.pdf",
        "pdf_page": "3, 5",
        "section_ref": "Para 3.2(c) & 3.3 Note 1",
        "supporting_quote": "The family income of student from all sources should not exceed Rs.2.50 lakh per annum... Income means gross income including income from all sources without any exemption and deductions available in the Income Tax Act.",
    },
    {
        "id": "st_pm_other_scholarship",
        "scheme_id": "st_post_matric",
        "rule_key": "no_other_scholarship",
        "condition_label": "Not Getting Any Other Scholarship/Stipend",
        "rule_type": "not_availing_other",
        "rule_params": {},
        "pdf_filename": "ST_Post_Matric_Scholarship_2022.pdf",
        "pdf_page": "3",
        "section_ref": "Para 3.2(e)",
        "supporting_quote": "The student should not be getting any other scholarship.",
    },
]


# Separate institute lists (Instruction 2: Keep ST and DEPwD lists SEPARATE, never auto-match/merge, allow manual verification)
ST_TOP_CLASS_INSTITUTES = [
    (1, "Indian Institute of Technology Delhi", "Hauz Khas, New Delhi 110016", "Delhi", "All Engineering Courses", 24),
    (2, "Indian Institute of Technology Kharagpur", "Kharagpur-721302", "West Bengal", "All Engineering Courses", 24),
    (3, "Indian Institute of Technology Kanpur", "Kalyanpur, Kanpur, Uttar Pradesh 208016", "Uttar Pradesh", "All Engineering Courses", 24),
    (4, "Indian Institute of Technology Bombay", "Powai, Mumbai-400076", "Maharashtra", "All Engineering Courses", 24),
    (5, "Indian Institute of Technology Guwahati", "Guwahati-781039", "Assam", "All Engineering Courses", 24),
    (6, "Indian Institute of Technology Roorkee", "Roorkee - Haridwar Highway, Uttarakhand 247667", "Uttarakhand", "All Engineering Courses including Architecture", 24),
    (7, "Indian Institute of Technology Madras", "Chennai-600036", "Tamil Nadu", "All Engineering Courses", 24),
    (18, "Indian Institute of Technology, Palakkad", "Ahalia Integrated Campus, Kozhippara, Kerala 678557", "Kerala", "All Engineering Courses", 24),
    (29, "National Institute of Technology Calicut", "NIT Campus P.O. Calicut-673601", "Kerala", "All Engineering Courses", 25),
    (39, "National Institute of Technology Tiruchirappalli", "Tiruchirappalli-620015", "Tamil Nadu", "All Engineering Courses", 25),
    (60, "Indian Institute of Information Technology, Kottayam, Kerala", "Valavoor - Chakkampuzha Rd, Kerala 686635", "Kerala", "Information Technology", 26),
    (87, "Indian Institute of Space Science and Technology (IIST)", "Valiamala P.O., Thiruvananthapuram-695547", "Kerala", "All Engineering Courses including dual degree and integrated courses", 28),
    (93, "Indian Institute of Management Ahmedabad", "Vastrapur, Ahmedabad-380015", "Gujarat", "All full time Management Courses", 28),
    (94, "Indian Institute of Management Bangalore", "Bannerghatta Road, Bangalore-560076", "Karnataka", "All full time Management Courses", 28),
    (97, "Indian Institute of Management Kozhikode", "IIMK Campus, PO, Kozhikode-673570", "Kerala", "All full time Management Courses", 28),
    (119, "National Law School of India University, Bangalore", "PO Bag-7201, Nagarbhavi, Bangalore-560072", "Karnataka", "All Law Courses including integrated courses", 30),
    (129, "The National University of Advanced Legal Studies (NUALS)", "NUALS Campus, H.M.T. Colony P.O., Kalamassery, Ernakulam-683503", "Kerala", "All Law Courses including integrated courses", 30),
    (132, "All India Institute of Medical Sciences Delhi", "Ansari Nagar, New Delhi 110029", "Delhi", "All Courses", 30),
    (136, "Christian Medical College, Vellore", "NH234, Thottapalayam, Vellore, Tamil Nadu 632004", "Tamil Nadu", "All full time courses", 31),
    (144, "Indian Institute of Science Bangalore", "CV Raman Avenue, Yeshwantpura, Bengaluru-560012", "Karnataka", "All Courses", 31),
    (153, "National Institute of Fashion Technology, Kannur", "Dharmasala, Parassinikadavu, Kerala 670563", "Kerala", "All Courses", 32),
    (164, "Tata Institute of Social Sciences (TISS), Mumbai", "V. N. Purav Marg, Deonar, Mumbai-400088", "Maharashtra", "All courses", 32),
    (209, "Indian Institute of Science Education & Research (IISER), Thiruvananthapuram, Kerala", "Maruthamala PO, Vithura, Thiruvananthapuram 695551", "Kerala", "All Full time courses", 35),
    (210, "Sree Chitra Tirunal Institute for Medical Sciences and Technology, Thiruvananthapuram", "Near Medical College, Jai Nagar W Road, Thiruvananthapuram 695011", "Kerala", "All Full Time Courses except Advance Certificate Programmes in Physiotherapy", 35),
    (233, "Institute of Hotel Management, Catering & Nutrition, Thiruvananthapuram", "G.V.Raja Road, Kovalam, Thiruvananthapuram, Kerala 695527", "Kerala", "Hotel Management Courses", 36),
    (241, "Government Medical College, Calicut", "Medical College Road, Kozhikode, Kerala 673008", "Kerala", "MBBS/BDS/MDS/MD/MS/DM/MCH", 37),
    (247, "Indian Institute of Science Education and Research, Berhampur", "Engineering School Road, NH-59, Berhampur-760010", "Odisha", "All Full time courses (added for 2022-23 onwards)", 37),
    (252, "All India Institute of Medical Sciences, Nagpur", "Plot No 2, Sector-20, MIHAN, Maharashtra 441108", "Maharashtra", "All Full time courses (added for 2022-23 onwards)", 38),
]

DEPWD_TOP_CLASS_INSTITUTES = [
    (1, "Indian Institute of Technology Delhi", "Hauz Khas, New Delhi-110016", "Delhi", "Engineering/Architecture (I-IITs)", 33),
    (2, "Indian Institute of Technology Kharagpur", "Kharagpur-721302", "West Bengal", "Engineering/Architecture (I-IITs)", 33),
    (4, "Indian Institute of Technology Bombay", "Powai, Mumbai-400076", "Maharashtra", "Engineering/Architecture (I-IITs)", 33),
    (7, "Indian Institute of Technology Chennai", "PO IIT, Chennai-600036", "Tamil Nadu", "Engineering/Architecture (I-IITs)", 33),
    (23, "National Institute of Technology Calicut", "NIT Campus P.O., Calicut-673601", "Kerala", "Engineering/Architecture (II-NITs)", 34),
    (58, "Indian Institute of Information & Technology, Kottayam", "Village Vallichira, Meenachil Taluk, Kottayam", "Kerala", "Engineering/Architecture (III-IIITs)", 36),
    (80, "Indian Institute of Space Science and Technology (IIST), Thiruvananthapuram", "Valiamala P.O., Thiruvananthapuram-695547", "Kerala", "Engineering/Architecture", 38),
    (84, "Indian Institute of Information Technology & Management Thiruvananthapuram", "Park Centre, Technopark Campus, Thiruvananthapuram", "Kerala", "Non-Govt IT Institutes", 38),
    (94, "Indian Institute of Management Ahmedabad", "Vastrapur, Ahmedabad-380015", "Gujarat", "Management (I-IIMs)", 39),
    (98, "Indian Institute of Management Kozhikode", "Kozhikode, Calicut-673601", "Kerala", "Management (I-IIMs)", 39),
    (128, "National Law School of India University", "PO Bag-7201, Nagarbhavi, Bangalore-560072", "Karnataka", "Law (NLUs)", 42),
    (138, "National University of Advanced Legal Studies, Kochi", "Kaloor, Kochi-682017", "Kerala", "Law (NLUs)", 43),
    (142, "All India Institute of Medical Sciences Delhi", "Ansari Nagar, New Delhi", "Delhi", "Medicine (Central Govt Medical Institutes)", 43),
    (154, "Govt. Medical College Calicut", "Kozhikode, Calicut-673008", "Kerala", "Medicine (Other Govt Medical Colleges)", 44),
    (155, "Medical College Thiruvananthapuram", "Thiruvananthapuram, Kerala-695011", "Kerala", "Medicine (Other Govt Medical Colleges)", 44),
    (168, "Sree Chitra Tirunal Institute of Medical Sciences and Technology, Thiruvananthapuram", "Thiruvananthapuram", "Kerala", "Medicine (Non-Govt Medical Colleges)", 45),
    (177, "Indian Institute of Science Bangalore", "Bangalore-560012", "Karnataka", "Science/Statistical Studies/Fundamental Research", 46),
    (184, "National Institute of Fashion Technology Kannur", "IHTT Campus, Thottada, Kizhunna-Post, Kannur-670007", "Kerala", "Fashion/Design", 46),
    (209, "Inst. of Hotel Mgt. Catering Tech. & Applied Nutrition Thiruvananthapuram", "G.V.Raja Road, Kovalam P.O. Thiruvananthapuram-695527", "Kerala", "Hospitality", 49),
    (220, "National Institute of Mentally Handicapped Secunderabad", "Manovikas Nagar, Secunderabad-500009", "Andhra Pradesh", "National Institutes (MSJ&E)", 50),
    (226, "National Institute for Empowerment of Persons with Multiple Disabilities Chennai", "East Coast Road, Muttukadu, Chennai-603112", "Tamil Nadu", "National Institutes (MSJ&E)", 50),
    (231, "Indian Institute of Science Education & Research, Thiruvananthapuram", "Thiruvananthapuram", "Kerala", "IISERs", 51),
    (248, "Indian Institute of Technology, Palakkad", "Ahalia Integrated Campus, Kozhippara P.O., Palakkad 678557", "Kerala", "Additional 135 Notified Institutes", 52),
    (374, "Indian Sign Language Research and Training Centre (ISLRTC)", "NSIC Business Park, Okhla Industrial Estate, New Delhi-110020", "Delhi", "Additional 135 Notified Institutes", 61),
    (375, "National Institute of Mental Health Rehabilitation (NIMHR)", "Sehore, Madhya Pradesh 466001", "Madhya Pradesh", "Additional 135 Notified Institutes", 61),
]


def seed_database(db_path: Path | str | None = None, reset: bool = False) -> None:
    """Initialize SQLite schema and populate schemes, unverified rules, separate institute lists, and initial evidence chunks."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        existing_count = conn.execute("SELECT COUNT(*) AS c FROM schemes").fetchone()["c"]
        if existing_count > 0 and not reset:
            return

        if reset:
            conn.execute("DELETE FROM verification_audit_log")
            conn.execute("DELETE FROM eligibility_rules")
            conn.execute("DELETE FROM institutes")
            conn.execute("DELETE FROM pdf_chunks WHERE is_live_pdf = 0")
            conn.execute("DELETE FROM schemes")

        for s in SCHEMES:
            conn.execute(
                """
                INSERT INTO schemes (
                    id, name, parent_scheme, ministry, scheme_type,
                    short_description, full_description, pdf_filename, pdf_title,
                    pdf_total_pages, document_currency_status, document_currency_note,
                    official_portal_url, grievance_portal_url, application_procedure_json,
                    benefits_json, required_documents_json, deadlines_json, highlights_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    s["id"],
                    s["name"],
                    s["parent_scheme"],
                    s["ministry"],
                    s["scheme_type"],
                    s["short_description"],
                    s["full_description"],
                    s["pdf_filename"],
                    s["pdf_title"],
                    s["pdf_total_pages"],
                    s["document_currency_status"],
                    s["document_currency_note"],
                    s["official_portal_url"],
                    s["grievance_portal_url"],
                    json.dumps(s["application_procedure"], ensure_ascii=False),
                    json.dumps(s["benefits"], ensure_ascii=False),
                    json.dumps(s["required_documents"], ensure_ascii=False),
                    json.dumps(s["deadlines"], ensure_ascii=False),
                    json.dumps(s["highlights"], ensure_ascii=False),
                ),
            )

        for r in ELIGIBILITY_RULES:
            conn.execute(
                """
                INSERT INTO eligibility_rules (
                    id, scheme_id, rule_key, condition_label, rule_type, rule_params_json,
                    pdf_filename, pdf_page, section_ref, supporting_quote,
                    is_contradictory, contradiction_note, verified, verification_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'pending')
                """,
                (
                    r["id"],
                    r["scheme_id"],
                    r["rule_key"],
                    r["condition_label"],
                    r["rule_type"],
                    json.dumps(r["rule_params"], ensure_ascii=False),
                    r["pdf_filename"],
                    r["pdf_page"],
                    r["section_ref"],
                    r["supporting_quote"],
                    r.get("is_contradictory", 0),
                    r.get("contradiction_note"),
                ),
            )

        for sl_no, name, location, state, courses, page_no in ST_TOP_CLASS_INSTITUTES:
            conn.execute(
                """
                INSERT INTO institutes (
                    list_source, scheme_id, sl_no, name, location, state, courses,
                    pdf_page, ocr_confidence_note, manually_verified
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    "st_top_class_252",
                    "st_national_scholarship",
                    sl_no,
                    name,
                    location,
                    state,
                    courses,
                    page_no,
                    "Extracted from scanned Annexure-I (ST 252 list, PDF pp. 24-38). Requires manual verification; kept separate from DEPwD list.",
                ),
            )

        for sl_no, name, location, state, courses, page_no in DEPWD_TOP_CLASS_INSTITUTES:
            conn.execute(
                """
                INSERT INTO institutes (
                    list_source, scheme_id, sl_no, name, location, state, courses,
                    pdf_page, ocr_confidence_note, manually_verified
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    "depwd_top_class_375",
                    "pwd_top_class",
                    sl_no,
                    name,
                    location,
                    state,
                    courses,
                    page_no,
                    "Extracted from DEPwD Annexure-I (375 entries, PDF pp. 33-61). Requires manual verification; kept separate from ST list.",
                ),
            )

        # Seed searchable evidence chunks from the extracted PDF passages (is_live_pdf=0)
        # When real PDFs are placed in documents/ and indexed via PyMuPDF, live chunks are added/replaced.
        for r in ELIGIBILITY_RULES:
            page_num = int(str(r["pdf_page"]).split("-")[0].split(",")[0].strip())
            conn.execute(
                """
                INSERT INTO pdf_chunks (
                    scheme_id, pdf_filename, page_number, section_heading,
                    source_url, chunk_text, is_live_pdf
                ) VALUES (?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    r["scheme_id"],
                    r["pdf_filename"],
                    page_num,
                    r["section_ref"],
                    next((s["official_portal_url"] for s in SCHEMES if s["id"] == r["scheme_id"]), ""),
                    f"[{r['condition_label']}] ({r['section_ref']}, PDF p.{r['pdf_page']}): {r['supporting_quote']}",
                ),
            )

        for s in SCHEMES:
            for step in s["application_procedure"]:
                page_num = int(str(step["page_no"]).split("-")[0].split(",")[0].strip())
                conn.execute(
                    """
                    INSERT INTO pdf_chunks (
                        scheme_id, pdf_filename, page_number, section_heading,
                        source_url, chunk_text, is_live_pdf
                    ) VALUES (?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        s["id"],
                        s["pdf_filename"],
                        page_num,
                        f"Application Procedure - {step['title']}",
                        s["official_portal_url"],
                        f"Application Step {step['step_no']} ({step['title']}): {step['description']} | Quote (PDF p.{step['page_no']}): {step['quote']}",
                    ),
                )
            for b in s["benefits"]:
                page_num = int(str(b["page_no"]).split("-")[0].split(",")[0].strip())
                conn.execute(
                    """
                    INSERT INTO pdf_chunks (
                        scheme_id, pdf_filename, page_number, section_heading,
                        source_url, chunk_text, is_live_pdf
                    ) VALUES (?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        s["id"],
                        s["pdf_filename"],
                        page_num,
                        f"Benefits - {b['component']}",
                        s["official_portal_url"],
                        f"Financial Benefit ({b['component']}): {b['amount']}. {b['notes']} (PDF p.{b['page_no']})",
                    ),
                )

        conn.commit()
    finally:
        conn.close()
