
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool
from .llm import get_llm
from .tools import get_sku_expiry_loss as raw_get_sku_expiry_loss
from .tools import search_voice_notes as raw_search_voice_notes

@tool
def get_sku_expiry_loss(sku_code: str) -> str:
    """
    Tool for the AI to look up the exact total expiry loss for a specific SKU code.
    Use this whenever you need to know how much money was lost due to expiry for a product.
    """
    return raw_get_sku_expiry_loss(sku_code)

@tool
def search_voice_notes(query: str = "") -> str:
    """
    Tool to read voice notes from stockists. Use this to find qualitative context, complaints, or reasons behind expiries.
    """
    return raw_search_voice_notes(query)

# Get our LLM (The Brain)
llm = get_llm()

# Give it BOTH tools (The Hands)
tools = [get_sku_expiry_loss, search_voice_notes]

# Create the LangGraph Agent
agent_graph = create_react_agent(llm, tools=tools)
