import semantic_kernel as sk
from semantic_kernel.agents import ChatCompletionAgent
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from dotenv import load_dotenv
load_dotenv()

def create_evaluator_agent(instructions, deployment_name, endpoint, api_key, agent_name):
    kernel = sk.Kernel()
    kernel.add_service(
        AzureChatCompletion(
            service_id="default",
            deployment_name=deployment_name,
            endpoint=endpoint,
            api_key=api_key,
        )
    )

    return ChatCompletionAgent(
        instructions=instructions,
        kernel=kernel,
        name=agent_name,
        description="Evaluates requirements in JSON and produces classified JSONs for ADO work items."
    )

# EVALUATOR_INSTRUCTIONS = """
# You are an evaluation agent for a digital product manager tool. Your input is a list of requirements in JSON format, each with fields like 'title', 'description', 'tags', 'priority'.

# For each, classify it as 'Feature', 'User Story', 'Task', or 'Bug'. Output a JSON object for each, with: 'title', 'description', 'work_item_type', 'priority', 'tags'.

# Only output valid JSON. No explanations.

# Input Example-
# [
#   {
#     "title": "Implement login functionality",
#     "description": "Allow users to log in using their email and password.",
#     "tags": ["authentication", "security"],
#     "priority": "High"
#   },
#   {
#     "title": "Fix broken link on homepage",
#     "description": "The 'Contact Us' link is not working.",
#     "tags": ["bug", "UI"],
#     "priority": "Medium"
#   }
# ]


# Expected Output Structure and Example - 
# [
#   {
#     "title": "Implement login functionality",
#     "description": "Allow users to log in using their email and password.",
#     "work_item_type": "User Story",
#     "priority": "High",
#     "tags": ["authentication", "security"]
#   },
#   {
#     "title": "Fix broken link on homepage",
#     "description": "The 'Contact Us' link is not working.",
#     "work_item_type": "Bug",
#     "priority": "Medium",
#     "tags": ["bug", "UI"]
#   }
# ]

# """