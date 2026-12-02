from dotenv import load_dotenv
import os
import re
from openai import AsyncAzureOpenAI
from agents import (
    Agent,
    Runner,
    function_tool,
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
)
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX
from pypdf import PdfReader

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

reader = PdfReader("notes/directory.pdf")
raw_pages = []
for page in reader.pages:
    text = page.extract_text()
    if text:
        raw_pages.append(text)

# The PDF inserts a newline between almost every word, so collapse whitespace first.
directory_text = " ".join(" ".join(raw_pages).split())

_department_pattern = re.compile(
    r"(?P<num>\d+)\.\s+"
    r"(?P<name>.+?)\s+"
    r"●\s+Topics:\s+(?P<topics>.+?)\s+"
    r"●\s+Phone number:\s+(?P<phone>.+?)\s+"
    r"●\s+Email:\s+(?P<email>.+?)\s+"
    r"●\s+Website:\s+(?P<website>\S+)",
    re.IGNORECASE,
)

directory_entries = []
for match in _department_pattern.finditer(directory_text):
    directory_entries.append(
        {
            "name": match.group("name").strip(),
            "topics": match.group("topics").strip(),
            "phone": match.group("phone").strip(),
            "email": match.group("email").strip(),
            "website": match.group("website").strip().rstrip("."),
        }
    )

def _format_directory_entry(entry: dict) -> str:
    return (
        f"Department: {entry['name']}\n"
        f"Topics: {entry['topics']}\n"
        f"Phone: {entry['phone']}\n"
        f"Email: {entry['email']}\n"
        f"Website: {entry['website']}"
    )

def _entry_matches(entry: dict, query: str) -> bool:
    haystack = f"{entry['name']} {entry['topics']}".lower()
    if query in haystack:
        return True
    words = [word for word in re.split(r"[^a-z0-9]+", query) if len(word) > 2]
    if not words:
        return False
    return all(word in haystack for word in words)

@function_tool
def uc_directory_search(topic: str) -> str:
    """Look up a UC department in the campus directory and return
    its phone number, email, and website.

    Args:
        topic: A department name or keywords from the user's question
            (for example "housing", "admissions", or "parking pass").
    """
    print(f"Tool called to look up the department for: {topic}")
    query = topic.strip().lower()
    if not query:
        return "Please provide a department name or topic to search."

    matches = [entry for entry in directory_entries if _entry_matches(entry, query)]
    if not matches:
        words = [word for word in re.split(r"[^a-z0-9]+", query) if len(word) > 3]
        for entry in directory_entries:
            haystack = f"{entry['name']} {entry['topics']}".lower()
            if any(word in haystack for word in words):
                matches.append(entry)

    if not matches:
        return (
            f"We could not find anything related to '{topic}' in the directory. "
            "Direct the student to the Automated Directory Attendant at (513) 556-6000."
        )

    return "\n\n".join(_format_directory_entry(entry) for entry in matches)

uc_directory_instructions = f"""{RECOMMENDED_PROMPT_PREFIX}
    You are a helpful assistant that can search the UC directory for information.

    Always call the uc_directory_search tool before answering questions about
    department contacts, phone numbers, emails, or websites. Pass department names
    or topic keywords from the user's question (for example "housing" or "financial aid").
    Use only the phone, email, and website returned by the tool. Do not invent contact details.

    If the tool finds a department, return its contact information clearly.
    If the tool does not find a match, direct the student to the Automated Directory
    Attendant at (513) 556-6000.
    """

uc_directory_agent = Agent(
    name="UC Directory Agent",
    instructions=uc_directory_instructions,
    model=azure_model,
    tools=[uc_directory_search],
)