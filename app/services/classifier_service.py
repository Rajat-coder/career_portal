from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.core.config import settings
import json

def classify_email(subject: str, body: str) -> dict:
    """
    Given an email subject and body, returns a classification.

    Returns a dict like:
    {
        "status": "INTERVIEW_INVITE",
        "company": "Razorpay",
        "confidence": 0.95
    }
    """

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,           # deterministic — same email always same result
        api_key=settings.OPENAI_API_KEY
    )

    classification_prompt = ChatPromptTemplate.from_template("""
                    You are an expert email classification system for job application emails.

                    Your task is to classify the email into EXACTLY ONE category.

                    EMAIL SUBJECT:
                    {subject}

                    EMAIL BODY:
                    {body}

                    ========================
                    CATEGORIES
                    ========================

                    1. INTERVIEW_INVITE
                    Use when:
                    - They want to schedule an interview, screening, recruiter call, assessment, or meeting
                    - They ask for availability
                    - They send a Calendly/scheduling link
                    - They mention next rounds/interview stages

                    Examples:
                    - "Are you available for a quick call?"
                    - "Please schedule your interview"
                    - "We would like to move forward with your application"

                    2. REJECTION
                    Use when:
                    - They are declining/rejecting the candidate
                    - They are not moving forward
                    - They selected another candidate
                    - They closed the role

                    Examples:
                    - "We will not be moving forward"
                    - "We chose another candidate"
                    - "Unfortunately..."

                    3. RECRUITER_PING
                    Use when:
                    - Cold outreach from recruiters
                    - Opportunity suggestions unrelated to an existing application
                    - Generic hiring outreach

                    Examples:
                    - "I came across your profile"
                    - "We have an exciting opportunity"

                    IMPORTANT:
                    If the email references a specific application already submitted,
                    DO NOT classify as RECRUITER_PING.

                    4. FOLLOW_UP
                    Use when:
                    - They ask for additional documents or information
                    - They ask the candidate to complete forms/tests
                    - Application status updates without rejection/interview
                    - Follow-up questions

                    Examples:
                    - "Please share your portfolio"
                    - "Can you complete this assignment?"
                    - "We need additional details"

                    5. NOISE
                    Use when:
                    - Newsletters
                    - Marketing emails
                    - Automated job alerts
                    - Spam
                    - Completely unrelated emails

                    ========================
                    CLASSIFICATION RULES
                    ========================

                    - Return ONLY ONE category
                    - Choose the MOST IMPORTANT action in the email
                    - If an email contains both interview scheduling and follow-up requests,
                    classify as INTERVIEW_INVITE
                    - If an email contains rejection language anywhere,
                    classify as REJECTION unless there is a clear future interview step
                    - Ignore signatures, disclaimers, unsubscribe text, and confidentiality notices
                    - Focus primarily on the latest/relevant human-written content
                    - Subject line is VERY IMPORTANT for classification

                    ========================
                    CONFIDENCE SCORING
                    ========================

                    0.95-1.0:
                    Very explicit wording

                    0.75-0.94:
                    Strong indicators but slightly indirect

                    0.50-0.74:
                    Some ambiguity

                    Below 0.50:
                    Weak or unclear signal

                    ========================
                    OUTPUT FORMAT
                    ========================

                    Return ONLY valid JSON.

                    {{
                    "status": "INTERVIEW_INVITE | REJECTION | RECRUITER_PING | FOLLOW_UP | NOISE",
                    "company": "detected company name or null",
                    "confidence": 0.0
                    }}
                    """)

    chain = classification_prompt | llm
    response = chain.invoke({
        "subject": subject,
        "body": body[:2000]
    })

    try:
        return json.loads(response.content)
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error in classify_email: {str(e)}")
        text = response.content.strip()
        start = text.find("{")
        end = text.rfind("}") + 1
        return json.loads(text[start:end])