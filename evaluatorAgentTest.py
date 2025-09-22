import asyncio
import configuration as cfg
from azure.identity import DefaultAzureCredential
from utilities import get_kv_secret_value, load_instructions
from evaluatorAgent import create_evaluator_agent

# Simulated requirements data
requirements ={
    "Capturing Non-Functional Requirements": [
        {
            "Question": "Any performance expectations?",
            "summary": "Customer-facing apps should have response times under 200ms; databases require failover in under 5 minutes."
        },
        {
            "Question": "What about compliance or legal requirements?",
            "summary": "GDPR and ISO 27001 compliance is mandatory. Some databases must stay in designated regions due to data residency."
        },
        {
            "Question": "How important is scalability?",
            "summary": "Extremely important. Needs elastic scaling for apps and databases. AI workloads require on-demand GPU resources."
        }
    ],
    "Clarifying Scope and Priorities": [
        {
            "Question": "Which features are essential vs. nice-to-have?",
            "summary": "Essential: secure landing zone, CI/CD automation, database modernization, AI landing zone (Azure OpenAI, ML services). Nice-to-have: cost dashboards, developer self-service portals."
        },
        {
            "Question": "Any constraints we should know?",
            "summary": "Budget cap for year one, initial migration to finish in six months, some legacy Oracle workloads may need later re-platforming."
        },
        {
            "Question": "What risks or blockers do you foresee?",
            "summary": "Migration downtime, lack of internal cloud skills, resistance from teams accustomed to on-premises tools."
        },
        {
            "Question": "Any dependencies?",
            "summary": "Dependence on networking/security teams for policy enforcement and third-party vendors managing some legacy databases."
        }
    ],
    "Current Processes and Workflows": [
        {
            "Question": "Can you describe the steps in your current process for deploying applications?",
            "summary": "New app requests start with server requests from IT, procurement, manual configuration of OS, networking, and databases, after which developers can deploy. Process is heavily manual and time-consuming."
        },
        {
            "Question": "Are there secondary users we should consider?",
            "summary": "Yes: database admins, security officers, compliance managers. They need secure, automated tools for auditability."
        },
        {
            "Question": "What tasks are most time-consuming?",
            "summary": "Database patching, compliance reporting, scaling apps during peak cycles."
        },
        {
            "Question": "What tools or systems do you currently use?",
            "summary": "VMware for virtualization, Oracle DB and SQL Server on-prem, SCCM for patching, GitHub/Jenkins for CI/CD. No centralized monitoring; disparate tools per team."
        }
    ],
    "High-Level Architecture Sessions": [
        {
            "Question": "For the high-level architecture sessions, do you prefer multiple focused sessions or a condensed workshop?",
            "summary": "Start with a condensed workshop for alignment, then break into focused sessions."
        },
        {
            "Question": "We’ll cover dependencies, tooling, migration requirements, third-party, current design. Anything else?",
            "summary": "Include security architecture and data flow diagrams for compliance."
        },
        {
            "Question": "Who should be involved from your side?",
            "summary": "Enterprise architects, security leads, integration specialists."
        }
    ],
    "Individual App Team Kick-off": [
        {
            "Question": "Who should we connect with from your side?",
            "summary": "Each application team lead, technical SMEs, and an operations contact for continuity."
        },
        {
            "Question": "How would you prefer we establish ways of working?",
            "summary": "Shared Teams channel, weekly syncs, kickoff deck outlining roles and expectations."
        },
        {
            "Question": "Can we confirm participants for the next session?",
            "summary": "List to be shared by tomorrow; send a placeholder invite."
        }
    ],
    "Infrastructure Session – Landing Zone Strategy": [
        {
            "Question": "Who should attend?",
            "summary": "Cloud infrastructure leads, network architects, and governance representative."
        },
        {
            "Question": "Do you have existing patterns or preferences we should be aware of?",
            "summary": "Uses hub-and-spoke model with policy-driven controls. Reference architecture to be shared."
        },
        {
            "Question": "Would you like us to propose enhancements or stick to existing standards?",
            "summary": "Propose enhancements but align with compliance and cost optimization."
        }
    ],
    "Stakeholder Engagement and Communication": [
        {
            "Question": "Who else should we speak with?",
            "summary": "Application owners, database administrators, and compliance leads."
        },
        {
            "Question": "How do you prefer updates?",
            "summary": "Dashboards for real-time progress, weekly email summaries, monthly steering meetings."
        },
        {
            "Question": "Would you like to validate requirements after this session?",
            "summary": "Yes, share a summary for review."
        },
        {
            "Question": "Who will approve requirements and deliverables?",
            "summary": "Stakeholder will approve technical requirements; CIO gives final sign-off."
        }
    ],
    "Success Metrics and Outcomes": [
        {
            "Question": "What outcomes or success metrics are you aiming for?",
            "summary": "Migration: 25% infrastructure cost reduction, 99.9% uptime in year one. AI: enable 2 workforce automation pilot agents in 6 months."
        },
        {
            "Question": "How do you currently measure success, and how might this project change that?",
            "summary": "Current: uptime and cost. With project: add deployment frequency, database recovery times, AI models deployed."
        },
        {
            "Question": "What would success look like in the short term vs. long term?",
            "summary": "Short-term (3-6 months): migrate 5 apps w/ databases, set up AI landing zone, launch 1 internal AI agent. Long-term (1-2 years): 20 apps migrated, databases modernized, 10+ AI agents in use."
        }
    ]
}

async def test_evaluator_agent():
    # Retrieve secrets from key vault (same as orchestrator)
    credential = DefaultAzureCredential()
    agent_settings = get_kv_secret_value(
        credential, ["AZURE-OPENAI-API-KEY", "AZURE-OPENAI-ENDPOINT", "AZURE-OPENAI-DEPLOYMENT-NAME"]
    )

    agent = create_evaluator_agent(
        instructions=load_instructions(cfg.EVALUATOR_INSTRUCTIONS),
        deployment_name=agent_settings["AZURE-OPENAI-DEPLOYMENT-NAME"],
        endpoint=agent_settings["AZURE-OPENAI-ENDPOINT"],
        api_key=agent_settings["AZURE-OPENAI-API-KEY"],
        agent_name=cfg.EVALUATOR_NAME
    )

    import json
    input_json = json.dumps(requirements, indent=2)
    output = ""
    async for response in agent.invoke(input_json):
        if response.content:
            output += str(response.content)
    print("Running Evaluation Agent now.......")
    print("Evaluator Agent Output:\n", output)

if __name__ == "__main__":
    asyncio.run(test_evaluator_agent())