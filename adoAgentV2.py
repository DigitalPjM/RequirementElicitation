import requests

class AzureDevOpsPlugin:
    def __init__(self, organization_url, project, pat):
        self.organization_url = organization_url
        self.project = project
        self.pat = pat
        self.auth = ("", self.pat) #requests.auth.HTTPBasicAuth('', self.pat)
        self.headers = {
            'Content-Type': 'application/json-patch+json'
        }

    def create_work_item(self, work_item_type: str, workitem: dict):
        url = f"{self.organization_url}/{self.project}/_apis/wit/workitems/${work_item_type}?api-version=6.0"
        body = [
            {
                "op": "add",
                "path": "/fields/System.Title",
                "value": workitem["title"]
            }
        ]

        if workitem.get("description"):
            body.append({
                "op": "add",
                "path": "/fields/System.Description",
                "value": workitem["description"]
            })

        if workitem.get("acceptance_criteria"):
                body.append({
                    "op": "add",
                    "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria",
                    "value": workitem["acceptance_criteria"]
                })
        if workitem.get("effort"):
            body.append({
                "op": "add",
                "path": "/fields/Microsoft.VSTS.Scheduling.Effort",
                "value": workitem["effort"]
            })
        if workitem.get("iteration_path"):
            body.append({
                "op": "add",
                "path": "/fields/System.IterationPath",
                "value": workitem["iteration_path"]
            })

        if workitem.get("parent_id"):
            body.append({
                "op": "add",
                "path": "/relations/-",
                "value": {
                    "rel": "System.LinkTypes.Hierarchy-Reverse",
                    "url": f"{self.organization_url}/_apis/wit/workItems/{workitem['parent_id']}",
                    "attributes": {"comment": "Linking to parent"}
                }
            })

        response = requests.post(url, json=body, headers=self.headers, auth=self.auth)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            print(f"HTTP error occurred: {e} - Response: {response.text}")
            raise

        return response.json()


# --- Create Work Items ---
def create_work_items(data, AZURE_ORG_URL, AZURE_PROJECT, AZURE_PAT):
    plugin = AzureDevOpsPlugin(AZURE_ORG_URL, AZURE_PROJECT, AZURE_PAT)
    results = []
    print("Creating work items in Azure DevOps...")
    for epic in data["epics"]:
        epic_result = plugin.create_work_item(
            "Epic",
            {
                "title": epic["title"],
                "description": epic["description"]
            }
        )
        results.append(epic_result)
        print(f"Created Epic: {epic['title']} (ID: {epic_result['id']})")

        for feature in epic["features"]:
            feature_result = plugin.create_work_item(
                "Feature",
                {
                    "title": feature["name"],
                    #description=f"Feature Timeline: {feature['timeline']}",
                    "parent_id": epic_result['id']
                }
            )
            print(f"  ↳ Created Feature: {feature['name']} (ID: {feature_result['id']})")
            results.append(feature_result)
            for task in feature["tasks"]:
                task_description = f"""
                {task['description']}
                
                **Acceptance Criteria:** {task['acceptance_criteria']}
                **Effort:** {task['effort']} points
                """
                task_result = plugin.create_work_item(
                    "Task",
                    {
                        "description": task_description,
                        "title": task["title"],
                        "parent_id": feature_result['id']
                    }
                )
                print(f"    ↳ Created Task: {task['title']} (ID: {task_result['id']})")
                results.append(task_result)
    return results


# import utilities as util
# import configuration as cfg
# from azure.identity import DefaultAzureCredential

# settings = util.get_kv_secret_value(DefaultAzureCredential(), ["ADO-PAT-TEMP"])  # Ensure PAT is available

# work_items_path = cfg.EXTRACTED_DATA + "/WorkItems.json"
# work_items_json = util.read_from_json(work_items_path)
# if work_items_json:
#     print(f"Creating work items in ADO project '{cfg.ADO_PROJECT}'...")
#     print(settings["ADO-PAT-TEMP"])
#     ado_results = create_work_items(work_items_json, cfg.ADO_ORG_URL, cfg.ADO_PROJECT, settings["ADO-PAT-TEMP"])
#     print(ado_results[0])