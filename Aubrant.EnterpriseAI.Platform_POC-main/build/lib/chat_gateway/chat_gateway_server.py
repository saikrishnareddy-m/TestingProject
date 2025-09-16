
import os
import json
import yaml
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from pathlib import Path
from typing import Optional, Dict, Any, List

# Import mcp-use client and agent
from mcp_use import MCPAgent, MCPClient

# Import LangChain components for LLM integration
from langchain_community.chat_models import ChatOllama # Example for Ollama
from langchain_core.messages import HumanMessage # For agent input

# --- Configuration Loading ---
# Path to the central config directory (relative to this file)
CONFIG_DIR = Path(__file__).parents[2] / 'config'

# Load MCP Server configurations from servers.json
try:
    with open(CONFIG_DIR / 'servers.json', 'r') as f:
        MCP_SERVERS_CONFIG = json.load(f)
except FileNotFoundError:
    raise RuntimeError(f"servers.json not found at {CONFIG_DIR / 'servers.json'}")

# Load LLM configurations from llms.yaml
try:
    with open(CONFIG_DIR / 'llms.yaml', 'r') as f:
        LLM_CONFIG = yaml.safe_load(f)
except FileNotFoundError:
    raise RuntimeError(f"llms.yaml not found at {CONFIG_DIR / 'llms.yaml'}")

# --- Global Agent Storage (for session management) ---
# In a production system, this would be backed by a persistent store (e.g., Redis)
# and would handle agent state across requests.
user_agents: Dict[str, MCPAgent] = {}

# --- LLM Instantiation for MCPAgent ---
# This creates the default LLM instance that MCPAgent will use for reasoning.
# You can extend this to dynamically select LLMs based on user preferences.
DEFAULT_LLM_NAME = LLM_CONFIG.get("default_llm", "ollama_llama3")
DEFAULT_LLM_INFO = LLM_CONFIG["llms"].get(DEFAULT_LLM_NAME)

if not DEFAULT_LLM_INFO:
    raise RuntimeError(f"Default LLM '{DEFAULT_LLM_NAME}' not found in llms.yaml configuration.")

# Instantiate the LLM based on its type (currently only Ollama is shown)
if DEFAULT_LLM_INFO.get("type") == "ollama" or "ollama" in DEFAULT_LLM_NAME.lower():
    DEFAULT_LLM = ChatOllama(
        model=DEFAULT_LLM_INFO["model_name"],
        base_url=DEFAULT_LLM_INFO["api_url"]
    )
else:
    raise NotImplementedError(f"LLM type for '{DEFAULT_LLM_NAME}' not supported yet.")

# --- MCPClient Pool for MCPAgent ---
# Create a list of MCPClient instances that the MCPAgent can use.
# Each client connects to one of our backend MCP services.
mcp_clients_for_agent: List[MCPClient] = []
for server_info in MCP_SERVERS_CONFIG["servers"]:
    mcp_clients_for_agent.append(MCPClient(server_info["url"]))

# --- FastAPI App Initialization ---
app = FastAPI(
    title="MCP Hub (Chat Gateway)",
    description="Central gateway for routing requests to LLMs and various MCP Servers.",
    version="1.0.0"
)

# --- Data Models ---
class ChatRequest(BaseModel):
    user_id: str
    role: str # In a real app, this would come from a trusted session token
    prompt: str
    conversation_history: List[Dict[str, str]] = [] # For agent memory/context
    selected_llm: Optional[str] = None # For explicit LLM selection from UI

class ChatResponse(BaseModel):
    response: str

# --- Core Endpoints ---

@app.post("/api/chat", response_model=ChatResponse)
async def chat_handler(chat_request: ChatRequest):
    """
    This is the main endpoint for all user interactions.
    It will receive a prompt, pass it to the MCPAgent, and return a response.
    """
    
    user_id = chat_request.user_id
    user_role = chat_request.role # Role is still passed for RBAC enforcement at MCP level

    # Get or create the MCPAgent for this user session
    if user_id not in user_agents:
        print(f"Creating new MCPAgent for user: {user_id}")
        user_agents[user_id] = MCPAgent(
            llm=DEFAULT_LLM, # The LLM for the agent's reasoning
            clients=mcp_clients_for_agent, # The MCPClients for tool access
            max_steps=10, # Max steps for agent to prevent infinite loops
            # You can pass conversation history here if you want the agent to have memory
            # messages=[HumanMessage(content=msg["content"]) for msg in chat_request.conversation_history]
        )

    agent = user_agents[user_id]

    try:
        # The MCPAgent.run() method will now handle:
        # 1. Determining if the prompt is a general question or requires a tool.
        # 2. Selecting the correct tool from the mcp_clients_for_agent pool.
        # 3. Executing the tool via the MCPClient.
        # 4. Formatting the response.
        
        # Pass the X-User-Role header so the MCP servers can use it for RBAC.
        # The MCPAgent will pass this header through its MCPClient to the MCP servers.
        headers = {"X-User-Role": user_role}
        
        # The agent expects a list of messages or a string. For simplicity, we pass the prompt string.
        agent_response = await agent.run(chat_request.prompt, headers=headers)
        
        return ChatResponse(response=agent_response)

    except Exception as e:
        print(f"Error in chat_handler for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


@app.get("/health", summary="Health Check")
async def health_check():
    """
    Simple health check endpoint to confirm the Hub is running.
    """
    return {"status": "ok", "service": "MCP Hub (Chat Gateway)"}

# To run this server:
# uvicorn backend.chat_gateway.chat_gateway_server:app --host 0.0.0.0 --port 8000 --reload
