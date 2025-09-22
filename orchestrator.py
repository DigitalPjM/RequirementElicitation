"""
Orchestrator for Requirement Elicitation Agents
Integrates Data Extractor Agent, Evaluator Agent, and ADO Agent for end-to-end workflow.
"""

import asyncio
import os
import json
import chainlit as cl
import configuration as cfg
import utilities as util
from azure.identity import DefaultAzureCredential
from dataExtractor import create_data_extractor_agent
from evaluatorAgent import create_evaluator_agent
from adoAgent import create_ado_agent
from adoAgentV2 import create_work_items


class RequirementOrchestrator:
    def __init__(self):
        self.credential = DefaultAzureCredential()
        self.agent_settings = util.get_kv_secret_value(
            self.credential, [
                "AZURE-OPENAI-API-KEY",
                "AZURE-OPENAI-ENDPOINT",
                "AZURE-OPENAI-DEPLOYMENT-NAME",
                "ADO-PAT-TEMP"  # Use a temp PAT for testing; replace with actual PAT key name if needed
            ]
        )
        
        # Initialize agents lazily to avoid startup delays
        self.data_extractor_agent = None
        self.evaluator_agent = None
        # self.ado_agent = None
    
    def _initialize_data_extractor_agent(self):
        if self.data_extractor_agent is None:
            extractor_instructions = util.load_instructions(cfg.DATA_EXTRACTOR_INSTRUCTIONS)
            self.data_extractor_agent = create_data_extractor_agent(
                instructions=str(extractor_instructions),
                deployment_name=self.agent_settings["AZURE-OPENAI-DEPLOYMENT-NAME"],
                endpoint=self.agent_settings["AZURE-OPENAI-ENDPOINT"],
                api_key=self.agent_settings["AZURE-OPENAI-API-KEY"],
                agent_name=cfg.DATA_EXTRACTOR_NAME
            )
        return self.data_extractor_agent
    
    def _initialize_evaluator_agent(self):
        if self.evaluator_agent is None:
            evaluator_instructions = util.load_instructions(cfg.EVALUATOR_INSTRUCTIONS)
            self.evaluator_agent = create_evaluator_agent(
                instructions=str(evaluator_instructions),
                deployment_name=self.agent_settings["AZURE-OPENAI-DEPLOYMENT-NAME"],
                endpoint=self.agent_settings["AZURE-OPENAI-ENDPOINT"],
                api_key=self.agent_settings["AZURE-OPENAI-API-KEY"],
                agent_name=cfg.EVALUATOR_NAME
            )
        return self.evaluator_agent
    
    # def _initialize_ado_agent(self):
    #     if self.ado_agent is None:
    #         ado_instructions = util.load_instructions(cfg.ADO_AGENT_INSTRUCTIONS)
    #         self.ado_agent = create_ado_agent(
    #             instructions=str(ado_instructions),
    #             deployment_name=self.agent_settings["AZURE-OPENAI-DEPLOYMENT-NAME"],
    #             endpoint=self.agent_settings["AZURE-OPENAI-ENDPOINT"],
    #             api_key=self.agent_settings["AZURE-OPENAI-API-KEY"],
    #             agent_name=cfg.ADO_AGENT_NAME,
    #             instructions_path="Instructions/ado_instructions.txt"
    #         )
    #     return self.ado_agent

    def validate_configuration(self):
        """Validate that all required configuration is available"""
        missing_configs = []
        
        # Check directories
        if not os.path.exists(cfg.FILE_INPUTS):
            missing_configs.append(f"Input directory: {cfg.FILE_INPUTS}")
        
        # Check instruction files exist
        instruction_files = [
            cfg.DATA_EXTRACTOR_INSTRUCTIONS,
            cfg.EVALUATOR_INSTRUCTIONS, 
            cfg.ADO_AGENT_INSTRUCTIONS
        ]
        
        for instruction_file in instruction_files:
            if not os.path.exists(f"Instructions/{instruction_file}"):
                missing_configs.append(f"Instruction file: Instructions/{instruction_file}")
        
        return missing_configs

    async def run_pipeline(self):
        try:
            await cl.Message(content="🚀 Starting requirement elicitation pipeline...", author="System").send()

            # Validate input directory exists
            if not os.path.exists(cfg.FILE_INPUTS):
                await cl.Message(content=f"❌ Input directory not found: {cfg.FILE_INPUTS}", author="System").send()
                return None
            
            # Ensure output directory exists
            os.makedirs(cfg.EXTRACTED_DATA, exist_ok=True)

            # Step 1: Data Extraction
            await cl.Message(content="📂 Step 1: Processing input files and extracting data...", author="System").send()
            
            # Read all DOCX files from input directory (like in dataExtractor.py)
            collated_text = ""
            input_dir = cfg.FILE_INPUTS
            processed_files = []
            
            for file in os.listdir(input_dir):
                if file.endswith(".docx"):
                    try:
                        file_path = os.path.join(input_dir, file)
                        text = util.extract_from_docx(file_path)
                        if text and text.strip():
                            collated_text += text + "\n"
                            processed_files.append(file)
                            await cl.Message(content=f"   ✓ Processed: {file}", author="System").send()
                        else:
                            await cl.Message(content=f"   ⚠️ Empty file: {file}", author="System").send()
                    except Exception as e:
                        await cl.Message(content=f"   ❌ Failed to process {file}: {str(e)}", author="System").send()
            
            if not collated_text.strip():
                await cl.Message(content="❌ No valid content found in DOCX files", author="System").send()
                return None
                
            await cl.Message(content=f"📄 Processed {len(processed_files)} files. Generating QnA summary...", author="System").send()
            
            # Initialize and use data extractor agent
            try:
                data_extractor = self._initialize_data_extractor_agent()
                extractor_prompt = "Summarize " + collated_text
                extractor_response = await data_extractor.get_response(messages=extractor_prompt)
                qna_content = str(extractor_response.content)
                
                if not qna_content or not qna_content.strip():
                    await cl.Message(content="❌ Data extraction failed - no content generated", author="System").send()
                    return None
            except Exception as e:
                await cl.Message(content=f"❌ Data extraction failed: {str(e)}", author="System").send()
                return None
            
            # Save summary
            try:
                summary_path = cfg.EXTRACTED_DATA + "/Summary.json"
                util.write_to_json(qna_content, summary_path)
                await cl.Message(content="✅ QnA extraction complete. Summary saved.", author="System").send()
            except Exception as e:
                await cl.Message(content=f"❌ Failed to save summary: {str(e)}", author="System").send()
                return None

            # Step 2: Evaluation
            await cl.Message(content="🔍 Step 2: Evaluating requirements to generate work items...", author="System").send()
            
            try:
                # Initialize and use evaluator agent
                evaluator = self._initialize_evaluator_agent()
                evaluator_response = await evaluator.get_response(messages=str(qna_content))
                work_items_json = str(evaluator_response.content)
                
                if not work_items_json or not work_items_json.strip():
                    await cl.Message(content="❌ Evaluation failed - no work items generated", author="System").send()
                    return None
                print(work_items_json)
                # Validate JSON format
                try:
                    # Try to parse as JSON to validate
                    test_parse = json.loads(work_items_json) if isinstance(work_items_json, str) else work_items_json
                    if not isinstance(test_parse, list) and not isinstance(test_parse, dict):
                        raise ValueError("Work items must be JSON array or object")
                except (json.JSONDecodeError, ValueError) as e:
                    await cl.Message(content=f"❌ Invalid work items format: {str(e)}", author="System").send()
                    return None
                    
            except Exception as e:
                await cl.Message(content=f"❌ Evaluation failed: {str(e)}", author="System").send()
                return None
            
            # Save work items
            print(work_items_json)
            try:
                work_items_path = cfg.EXTRACTED_DATA + "/WorkItems.json"
                util.write_to_json(work_items_json, work_items_path)
                await cl.Message(content="✅ Work item evaluation complete. Items classified and saved.", author="System").send()
            except Exception as e:
                await cl.Message(content=f"❌ Failed to save work items: {str(e)}", author="System").send()
                return None

            # Step 3: ADO Agent
            await cl.Message(content="🔧 Step 3: Creating work items in Azure DevOps...", author="System").send()
            
            try:
                # # Initialize and use ADO agent
                # ado_agent = self._initialize_ado_agent()
                # ado_results = await ado_agent.create_workitems(
                #     org_url=cfg.ADO_ORG_URL,
                #     pat=self.agent_settings["ADO-PAT"],
                #     project=cfg.ADO_PROJECT,
                #     json_path=work_items_path
                # )
                work_items_json = util.read_from_json(work_items_path)
                ado_results = create_work_items(work_items_json, cfg.ADO_ORG_URL, cfg.ADO_PROJECT, self.agent_settings["ADO-PAT-TEMP"])
                # print(ado_results)
                if not ado_results:
                    await cl.Message(content="⚠️ No work items were created", author="System").send()
                    return []
                
                # If ado_results is a list of strings, parse each item
                if isinstance(ado_results, list) and ado_results and isinstance(ado_results[0], str):
                    try:
                        ado_results = [json.loads(item) for item in ado_results]
                    except Exception as e:
                        await cl.Message(content=f"❌ Failed to parse ado_results items: {str(e)}", author="System").send()
                        return None
                    
                # Count successful vs failed items
                successful_items = [item for item in ado_results if "error" not in item]
                # print (successful_items)
                failed_items = [item for item in ado_results if "error" in item]
                
                if failed_items:
                    await cl.Message(content=f"⚠️ {len(failed_items)} work items failed to create", author="System").send()
                    for failed in failed_items[:3]:  # Show first 3 failures
                        await cl.Message(content=f"   ❌ {failed.get('title', 'Unknown')}: {failed.get('error', 'Unknown error')}", author="System").send()
                
                await cl.Message(content=f"✅ ADO work item creation complete! Created {len(successful_items)} work items.", author="System").send()
                
            except Exception as e:
                await cl.Message(content=f"❌ ADO creation failed: {str(e)}", author="System").send()
                return None
            
            # Show summary
            summary_msg = f"""🎉 **Pipeline Complete!**
            
**Files Processed:** {len(processed_files)}
**Work Items Created:** {len(successful_items)}
**Failed Items:** {len(failed_items) if 'failed_items' in locals() else 0}
**Summary File:** {summary_path}
**Work Items File:** {work_items_path}
            """
            await cl.Message(content=summary_msg, author="System").send()
            
            return ado_results
            
        except Exception as e:
            await cl.Message(content=f"❌ Pipeline failed with unexpected error: {str(e)}", author="System").send()
            raise


# Global orchestrator instance
orchestrator = None

@cl.on_chat_start
async def start():
    global orchestrator
    
    await cl.Message(
        content="""# Requirement Elicitation Agent
        
Welcome! This system will:
1. **Extract** data from DOCX files in the InputFiles folder
2. **Evaluate** requirements and generate work items
3. **Create** work items in Azure DevOps
        
Please wait while we initialize the system...""",
        author="System"
    ).send()
    
    # Initialize orchestrator with validation
    try:
        await cl.Message(content="⚙️ Initializing agents...", author="System").send()
        orchestrator = RequirementOrchestrator()
        
        # Validate configuration
        await cl.Message(content="🔍 Validating configuration...", author="System").send()
        missing_configs = orchestrator.validate_configuration()
        if missing_configs:
            config_msg = "⚠️ **Configuration Issues Found:**\n" + "\n".join([f"• {config}" for config in missing_configs])
            await cl.Message(content=config_msg, author="System").send()
            await cl.Message(content="❌ Please fix these issues before running the pipeline.", author="System").send()
            return
        else:
            await cl.Message(content="✅ Configuration validated successfully!", author="System").send()
            
        await cl.Message(content="✅ Agents initialized successfully!", author="System").send()
        
        # Only show the start button after everything is validated
        await cl.Message(content="🎉 **System Ready!** All components initialized and validated.", author="System").send()
        
        # Create start button
        actions = [
            cl.Action(name="start_pipeline", payload={"action": "start"}, label="🚀 Start Pipeline")
        ]
        
        await cl.Message(
            content="Click the button below to begin processing your documents:",
            actions=actions,
            author="System"
        ).send()
        
    except Exception as e:
        await cl.Message(content=f"❌ Failed to initialize agents: {str(e)}", author="System").send()
        await cl.Message(content="Please check your configuration and try refreshing the page.", author="System").send()

@cl.action_callback("start_pipeline")
async def on_action(action):
    global orchestrator
    
    if orchestrator is None:
        await cl.Message(content="❌ Orchestrator not initialized. Please refresh and try again.", author="System").send()
        return
    
    await orchestrator.run_pipeline()

@cl.on_message
async def main(message: cl.Message):
    if message.content.lower() in ["start", "run", "begin", "go"]:
        global orchestrator
        if orchestrator is None:
            await cl.Message(content="❌ Orchestrator not initialized. Please use the start button above.", author="System").send()
            return
        await orchestrator.run_pipeline()
    else:
        await cl.Message(
            content="Use the 'Start Pipeline' button above or type 'start' to begin the requirement elicitation process.",
            author="System"
        ).send()