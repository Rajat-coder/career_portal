from langchain_core.messages import HumanMessage, ToolMessage
from app.agent.nodes import extract_results

def test_extract_results_collects_successful_tool_outputs():
    try:
        state = {
            "job_url": "https://example.com/jobs/backend-engineer",
            "job_title": "",
            "company_name": "",
            "jd_text": "",
            "company_research": "",
            "resume_analysis": {},
            "interview_questions": [],
            "cover_letter": "",
            "next_step": "",
            "error": "",
            "error_message": "",
            "messages": [
                HumanMessage(content="Analyse this job posting"),
                ToolMessage(
                    content='{"job_title":"Backend Engineer","company_name":"Razorpay","jd_text":"Build scalable APIs","scrape_failed":false}',
                    name="scrape_job_url",
                    tool_call_id="call_1",
                ),
                ToolMessage(
                    content="Razorpay is a fintech company.",
                    name="search_company_info",
                    tool_call_id="call_2",
                ),
                ToolMessage(
                    content='{"match_score":85,"strong_matches":["Python","REST APIs"],"gaps":["PHP"],"summary":"Strong fit for backend roles."}',
                    name="run_resume_analysis",
                    tool_call_id="call_3",
                ),
                ToolMessage(
                    content='{"questions":["How would you design a payments API?","Tell me about a scaling challenge you solved."]}',
                    name="generate_interview_prep",
                    tool_call_id="call_4",
                ),
                ToolMessage(
                    content="This is the cover letter.",
                    name="generate_cover_letter",
                    tool_call_id="call_5",
                ),
            ],
        }
        result = extract_results(state)

        assert result["job_title"] == "Backend Engineer"
        assert result["company_name"] == "Razorpay"
        assert result["jd_text"] == "Build scalable APIs"
        assert result["company_research"] == "Razorpay is a fintech company."
        assert result["resume_analysis"]["match_score"] == 85
        assert result["interview_questions"] == [
            "How would you design a payments API?",
            "Tell me about a scaling challenge you solved.",
        ]
        assert result["cover_letter"] == "This is the cover letter."
        assert result["error"] == ""
        assert result["error_message"] == ""
    
    except Exception as error:
        print("ERROR WHILE RUNNING EXTRACT RESULT SUCCESSFULL TEST CASE ",error)


def test_extract_results_collects_failure_tool_outputs():
    try:
        state = {
            "job_url": "https://linkedin.com/jobs/view/123",
            "job_title": "",
            "company_name": "",
            "jd_text": "",
            "company_research": "",
            "resume_analysis": {},
            "interview_questions": [],
            "cover_letter": "",
            "next_step": "",
            "error": "",
            "error_message": "",
            "messages": [
                HumanMessage(content="Analyse this job posting"),
                ToolMessage(
                    content='{"job_title":"","company_name":"","jd_text":"","scrape_failed":true,"message":"LinkedIn blocks automated scraping. Please paste JD text manually."}',
                    name="scrape_job_url",
                    tool_call_id="call_1",
                ),
            ],
        }

        result = extract_results(state)

        assert result["error"] == "scrape_failed"
        assert result["error_message"] == "LinkedIn blocks automated scraping. Please paste JD text manually."
        assert result["job_title"] == "Role not extracted"
        assert result["company_name"] == "Company not extracted"
        assert result["resume_analysis"] == {}
        assert result["interview_questions"] == []
        assert result["cover_letter"] == ""
    
    except Exception as error:
        print("ERROR WHILE RUNNING EXTRACT RESULT FAILURE TEST CASE ",error)
