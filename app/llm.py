from langchain_groq import ChatGroq

from app.config import GROQ_API_KEY, GROQ_MODEL


llm = ChatGroq(
    model=GROQ_MODEL,
    api_key=GROQ_API_KEY,
    temperature=0.2,

    # Provider-level retry
    max_retries=2,

    # Provider-level timeout (seconds)
    timeout=30
)