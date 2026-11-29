from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file locally


import streamlit as st
import sys
import os

# Ensure the app can find the 'agent' folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from agent.graph import agent_graph

# Configure the page
st.set_page_config(page_title="Demand Forecasting AI", page_icon="📈")
st.title("Demand Forecasting AI Agent 🤖")
st.markdown("I have **100% accurate access** to SKU expiry losses. Ask me about a product!")
st.info("Example: *'What is the expiry loss for SKU PFL1002?'*")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous chat messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Get user input
user_input = st.chat_input("Type your question here...")

if user_input:
    # Display user message
    st.chat_message("user").markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("assistant"):
        with st.spinner("Thinking and looking up data..."):
            try:
                # Call our LangGraph agent
                inputs = {"messages": [("user", user_input)]}
                response = agent_graph.invoke(inputs)
                
                # Extract the final AI response
                ai_response = response["messages"][-1].content
                
                st.markdown(ai_response)
                st.session_state.messages.append({"role": "assistant", "content": ai_response})
            except Exception as e:
                st.error(f"Error connecting to the AI brain. Did you set up the GOOGLE_API_KEY? Details: {e}")
