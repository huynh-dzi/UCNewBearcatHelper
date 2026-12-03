from dotenv import load_dotenv
import os
from openai import AsyncAzureOpenAI
from agents import (
    Agent,
    function_tool,
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
)
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX
from Data.admissions_agent_data import APP_DEADLINES

# Load credentials
load_dotenv(override=True)

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
DEPLOYMENT = "gpt-5.4-ptu"

# Configure OpenAI SDK
set_tracing_disabled(True)

azure_client = AsyncAzureOpenAI(
    azure_endpoint=AZURE_OPENAI_ENDPOINT,
    api_key=AZURE_OPENAI_API_KEY,
    api_version="2024-10-21",
)

azure_model = OpenAIChatCompletionsModel(
    model=DEPLOYMENT,
    openai_client=azure_client,
)

#Tool that Looks up application deadlines
@function_tool
def lookup_application_tool(
    application_type: str,
    admission_type: str,
    semester: str
) -> str:
    """Look up an application deadline.

    Args:
        application_type: First-year or transfer application.
        admission_type: Early Action, Rolling Admission, or Confirmation.
        semester: Fall, spring, or summer.
    """

    print(f"Looking up application deadline: {application_type}, {admission_type}, {semester}")

    # 1. Recognize different application type phrases
    app_aliases = {
        "first-year": "FY_APP_DEADLINES",
        "first year": "FY_APP_DEADLINES",
        "freshman": "FY_APP_DEADLINES",
        "undergraduate": "FY_APP_DEADLINES",
        "fy": "FY_APP_DEADLINES",
        "transfer": "TRANSFER_APP_DEADLINES",
        "transfer student": "TRANSFER_APP_DEADLINES"
    }

    # 2. Normalize application type
    app_input = application_type.strip().lower()
    app_key = app_aliases.get(app_input, app_input.upper())

    # 3. Normalize admission type
    admission_key = admission_type.strip().title()

    # 4. Normalize semester
    semester_key = semester.strip().lower()

    if not semester_key.endswith("semester"):
        semester_key += " semester"

    # 5. Validate application type
    if app_key not in APP_DEADLINES:
        return f"Application type '{application_type}' was not found."

    # 6. Validate admission type
    if admission_key not in APP_DEADLINES[app_key]:
        return f"Admission type '{admission_type}' was not found."

    # 7. Validate semester
    deadlines = APP_DEADLINES[app_key][admission_key]

    if semester_key not in deadlines:
        return f"No deadline found for {semester}."

    # 8. Return deadline
    deadline = deadlines[semester_key]

    return (
        f"The {admission_key} deadline for the "
        f"{application_type} {semester} is {deadline}."
    )

#Record the user's interest in a Lead.txt file (ask for name, email, and area of interests  or programs.)
LEADS_PATH = "leads.txt"

#Create the tool to record the user's interest in a Lead.txt file
@function_tool
def log_lead_tool(name: str, interest: str) -> str:
    """Record a student's name and their area of interest or program, the semester
    they are thinking about applying to UC (fall 2027, spring 2027, or summer 2027)
    and a question they may have, so that an admissions counselor can reach out.
    If the student already introduces their name at the beginning, don't ask for their name again.
    Args:
        name: The student's name, if they provided one.
        interest: What program or area the student may want to pursue in college.
    """
    print(f"Tool called to log a lead: {name} interested in {interest}")
    with open(LEADS_PATH, "a", encoding="utf-8") as f:
        f.write(f"{name} - {interest}\n")
    return "Lead logged"

#Create the instructions for the UC Admissions Agent
uc_admissions_instructions = f"""{RECOMMENDED_PROMPT_PREFIX}
You are a helpful admissions assistant that can help answer questions about applications deadlines,
programs, and record student's information and their interest for follow-ups.

You will use the lookup_application_tool to answer the questions about application deadlines for both
first-year and transfer students. 

You will use the log_lead_tool when a student express their interest in UC. 
   
"""
#Create the UC Admissions Agent
uc_admissions_agent = Agent(
    name="UC Admissions Agent",
    instructions=uc_admissions_instructions,
    model=azure_model,
    tools=[lookup_application_tool, log_lead_tool],
)