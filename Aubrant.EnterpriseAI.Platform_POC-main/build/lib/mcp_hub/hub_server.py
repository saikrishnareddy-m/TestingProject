
import os
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import httpx

# TODO: In the next step, we will properly import and use the mcp-use library.
# For now, we will simulate the connection.
# from mcp_use import MCPClient

# --- Configuration ---
# These will eventually be loaded from a config file or environment variables
HARVEST_MCP_URL = "http://localhost:8002/mcp"
QUICKBOOKS_MCP_URL = "http://localhost:8001/mcp"
LLM_API_URL = os.environ.get("LLM_API_URL", "http://localhost:11434/api/generate") # Example for Ollama

# --- FastAPI App Initialization ---
app = FastAPI(
    title="MCP Hub",
    description="Central gateway for routing requests to LLMs and various MCP Servers.",
    version="1.0.0"
)

# --- Data Models ---
class ChatRequest(BaseModel):
    user_id: str
    role: str # In a real app, this would come from a trusted session token
    prompt: str
    conversation_history: list = []

class ChatResponse(BaseModel):
    response: str

# --- Placeholder for User/Session Management ---
# In a real application, you would have a proper user database and session management.
# The user's role would be determined from a secure JWT or session cookie.
def get_user_role(request: Request) -> str:
    # For now, we'll trust the role sent in the request body for demonstration.
    # NEVER do this in production.
    return request.get("role", "employee")


# --- Core Endpoints ---

@app.post("/api/chat", response_model=ChatResponse)
async def chat_handler(chat_request: ChatRequest):
    """
    This is the main endpoint for all user interactions.
    It will receive a prompt, decide where to route it, and return a response.
    """
    
    # 1. Determine the user's role (in a secure way in the future)
    user_role = chat_request.role

    # 2. Use an LLM to determine the intent of the prompt.
    # This is a simplified example. A real implementation would be more robust.
    intent = await determine_intent_with_llm(chat_request.prompt)

    # 3. Route the request based on the intent.
    try:
        if "harvest" in intent.lower():
            # This is where we will use the mcp-use client
            print(f"Routing to Harvest MCP for user '{chat_request.user_id}' with role '{user_role}'")
            # TODO: Replace with mcp-use client call
            mcp_response = await call_mcp_server(HARVEST_MCP_URL, chat_request.prompt, user_role)
            return ChatResponse(response=mcp_response)

        elif "quickbooks" in intent.lower():
            # This is where we will use the mcp-use client
            print(f"Routing to QuickBooks MCP for user '{chat_request.user_id}' with role '{user_role}'")
            # TODO: Replace with mcp-use client call
            mcp_response = await call_mcp_server(QUICKBOOKS_MCP_URL, chat_request.prompt, user_role)
            return ChatResponse(response=mcp_response)

        else:
            # Default to a general LLM for a conversational response
            print("Routing to general LLM")
            llm_response = await call_general_llm(chat_request.prompt)
            return ChatResponse(response=llm_response)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def determine_intent_with_llm(prompt: str) -> str:
    # This is a placeholder function.
    # In a real scenario, you would have a more sophisticated prompt that asks the LLM
    # to classify the user's request (e.g., "is this about accounting, time tracking, or general conversation?")
    # and return a structured response (e.g., JSON).
    if "invoice" in prompt.lower() or "customer" in prompt.lower() or "bill" in prompt.lower():
        return "quickbooks"
    if "time" in prompt.lower() or "project" in prompt.lower() or "task" in prompt.lower():
        return "harvest"
    return "general"

async def call_mcp_server(url: str, prompt: str, role: str) -> str:
    # This is a placeholder for the mcp-use client call.
    # We are simulating the JSON-RPC call that the mcp server expects.
    # We are also passing the user's role in a custom header.
    headers = {
        "Content-Type": "application/json",
        "X-User-Role": role  # This is the header our RBACFastMCP will look for
    }
    # This is a simplified JSON-RPC body. The actual body from mcp-use might be more complex.
    json_rpc_body = {
        "jsonrpc": "2.0",
        "method": "execute_prompt", # This is a guess, the actual method might differ
        "params": {"prompt": prompt},
        "id": 1
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=json_rpc_body, headers=headers)
        response.raise_for_status()
        # Assuming the response is JSON-RPC and we need to extract the result
        return response.json().get("result", "No result found.")

async def call_general_llm(prompt: str) -> str:
    # Placeholder for a general LLM call
    # This example uses the Ollama API format.
    async with httpx.AsyncClient() as client:
        response = await client.post(LLM_API_URL, json={"model": "llama3", "prompt": prompt, "stream": False})
        response.raise_for_status()
        return response.json().get("response", "Sorry, I could not process that.")


@app.get("/health", summary="Health Check")
async def health_check():
    """
    Simple health check endpoint to confirm the Hub is running.
    """
    return {"status": "ok", "service": "MCP Hub"}

# To run this server:
# uvicorn mcp_hub.hub_server:app --host 0.0.0.0 --port 8000 --reload
