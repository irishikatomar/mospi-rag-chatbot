"""
Simple Streamlit UI for RAG chatbot
"""

import streamlit as st
import requests


# API endpoint
API_URL = "http://localhost:8000"


def main():
    st.title("MoSPI RAG Chatbot")
    st.write("Ask questions about MoSPI press releases and publications")
    
    # Check API health
    try:
        health_response = requests.get(f"{API_URL}/health", timeout=5)
        if health_response.status_code == 200:
            st.success("✓ API is running")
        else:
            st.error("API is not healthy")
            return
    except Exception as e:
        st.error(f"Cannot connect to API at {API_URL}. Make sure the API is running.")
        st.info("Start the API with: python -m src.api.api")
        return
    
    # Input box
    question = st.text_input("Enter your question:")
    
    if st.button("Ask") and question:
        with st.spinner("Thinking... This may take 30-60 seconds..."):
            try:
                response = requests.post(
                    f"{API_URL}/ask",
                    json={"question": question},
                    timeout=90
                )
                response.raise_for_status()
                result = response.json()
                
                # Display answer
                st.subheader("Answer:")
                answer = result.get('answer', 'No answer received')
                if answer:
                    st.write(answer)
                else:
                    st.warning("No answer received from the chatbot")
                
                # Display sources
                sources = result.get('sources', [])
                if sources:
                    st.subheader("Sources:")
                    for source in sources:
                        st.write(f"- **{source.get('title', 'Unknown')}**")
                        st.write(f"  {source.get('url', 'No URL')}")
                else:
                    st.info("No sources found")
                    
            except requests.exceptions.Timeout:
                st.error("Request timed out. The model is taking too long to respond. Please try again or ask a simpler question.")
            except requests.exceptions.RequestException as e:
                st.error(f"Connection error: {str(e)}. Make sure the API is running.")
            except Exception as e:
                st.error(f"Error: {str(e)}")


if __name__ == "__main__":
    main()
