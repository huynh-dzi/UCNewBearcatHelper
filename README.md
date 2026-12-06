# UC New Bearcat Helper Project

This project is designed to help new prospective students and parents to know more about UC before they start their application process. Users can ask questions about application deadlines, financial aids, and contact information of UC departments. UC New Bearcat Helper is meant to direct user to the right information or, at least, the resources that they can get information from (UC websites, general direct line, etc.).

# Admissions Agent

Provides information about application deadlines and records student's record if they are interested in UC.

## - Files

- `Data.admissions_agent_data.py`: application types, semesters, and deadlines data.
- `Agents.admissions_agent.py`: look up applications tool, and log lead tool

# Directory Agent

Provides contact information (phone number, email address, and website) of UC departments. If the department is not included in the provided list, the agent will tell the user to contact the Automated Directory Attendant instead.

## - Files

- `notes/directory.pdf`: lists of UC departments that new students usually ask about the most.
- `Agents.directory_agent.py`: directory search tool

# Financial Aid Agent (Enrollment Services)

Covers financial aid, scholarships, tuition, billing, and transcripts.

## - Files

- `Data.financial_aid_data.py`: the facts the agent can use. Each answer links to an official UC page.
- `Agents.financial_aid_agent.py`: the lookup tool, the agent, and the test cases.
