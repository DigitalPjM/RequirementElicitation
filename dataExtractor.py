from urllib import response
from numpy import dtype
import semantic_kernel as sk
from semantic_kernel.agents import ChatCompletionAgent
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

import utilities as util
from azure.identity import DefaultAzureCredential
import configuration as cfg
import asyncio
import os

def create_data_extractor_agent(instructions: str, deployment_name: str, endpoint: str, api_key: str, agent_name: str) -> ChatCompletionAgent:
    kernel = sk.Kernel()
    service = AzureChatCompletion(
        service_id="default",
        deployment_name=deployment_name,
        endpoint=endpoint,
        api_key=api_key,
    )
    kernel.add_service(service)
    # kernel.add_plugin(KubernetesDeploymentPlugin(), plugin_name="KubernetesDeploymentPlugin")

    return ChatCompletionAgent(
        kernel=kernel, name=agent_name, instructions=instructions
    )

async def main():
    credential = DefaultAzureCredential()
    agent_settings = util.get_kv_secret_value(
        credential, ["AZURE-OPENAI-API-KEY", "AZURE-OPENAI-ENDPOINT", "AZURE-OPENAI-DEPLOYMENT-NAME"]
    )

    extractor_instructions = util.load_instructions(cfg.DATA_EXTRACTOR_INSTRUCTIONS)
    extractor_agent = create_data_extractor_agent(
        instructions=str(extractor_instructions),
        deployment_name=agent_settings["AZURE-OPENAI-DEPLOYMENT-NAME"],
        endpoint=agent_settings["AZURE-OPENAI-ENDPOINT"],
        api_key=agent_settings["AZURE-OPENAI-API-KEY"],
        agent_name=cfg.DATA_EXTRACTOR_NAME
    )

    collated_text = ""
    input_dir = cfg.FILE_INPUTS
    for file in os.listdir(input_dir):
        if file.endswith(".docx"):
           text = util.extract_from_docx(os.path.join(input_dir, file))
           collated_text += text + "\n"

    print(collated_text)

    response = await extractor_agent.get_response(messages="Summarize" + collated_text)
    print(response.content)

    util.write_to_json(str(response.content), cfg.EXTRACTED_DATA + "/Summary.json")
           

if __name__ == "__main__":
    asyncio.run(main())