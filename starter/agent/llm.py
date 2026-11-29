
import os
from langchain_openai import ChatOpenAI

def get_llm():
    # We use OpenAI's GPT model. Temperature 0 ensures it doesn't get "creative" with facts.
    return ChatOpenAI(model="gpt-4o-mini", temperature=0)
