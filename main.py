import streamlit as st
from agent import run_agent, SYSTEM_PROMPT

# Apply dark mode basic layout explicitly
st.set_page_config(page_title="AI Agent - Coding Assistant", page_icon="🤖", layout="wide")

st.title("🤖 AI Agent (Cursor Clone)")
st.caption("Your local AI coding assistant")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []
    
# Initialize internal message trace for the model
if "model_messages" not in st.session_state:
    st.session_state.model_messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

# Display chat history from UI perspective
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Accept user input
if prompt := st.chat_input("How can I help you code today?"):
    # Add user message to UI state
    st.session_state.messages.append({"role": "user", "content": prompt})
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)

    # Add to model internal messages
    st.session_state.model_messages.append({"role": "user", "content": prompt})

    # Prepare assistant response block
    with st.chat_message("assistant"):
        # We will use status blocks to show what the agent is doing
        status_box = st.status("Thinking...", expanded=True)
        response_placeholder = st.empty()
        
        final_output = ""
        
        # Run agent
        for update in run_agent(st.session_state.model_messages):
            if update["type"] == "plan":
                status_box.write(f"🧠 **Plan:** {update['content']}")
            elif update["type"] == "action":
                status_box.write(f"🔨 **Action:** {update['content']}")
            elif update["type"] == "observation":
                with status_box.expander("👁️ Observation"):
                    st.code(update["content"])
            elif update["type"] == "error":
                status_box.error(update["content"])
                status_box.update(label="Finished with error", state="error", expanded=False)
                break
            elif update["type"] == "output":
                final_output = update["content"]
                response_placeholder.markdown(final_output)
                status_box.update(label="Done!", state="complete", expanded=False)
                break
                
        if final_output:
            # Save final output to UI chat history
            st.session_state.messages.append({"role": "assistant", "content": final_output})
