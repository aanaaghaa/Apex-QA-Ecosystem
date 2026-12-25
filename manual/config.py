import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()
ALLOWED_ATTRS={
    #Automation
    "id", "name", "type", "placeholder","href", "role","aria-label","for", "value","data-test", "class",
    #Manual
    "required","minlength","maxlength","pattern", "disabled", "readonly"
    }
NOISY_TAGS=["script", "style", "svg", "noscript", "meta", "link", "iframe", "path", "g", "footer", "img"]

MAX_REPEATED_CARDS = 2
CARD_SELECTORS = "a.card, div.card"

LLM_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

def get_llm(temperature: float = 0, model: str | None = None) -> ChatGoogleGenerativeAI:
    api_key=os.getenv("GOOGLE_API_KEY")
    primary = ChatGoogleGenerativeAI(model=model or LLM_MODEL, google_api_key=api_key)
    fallbacks = [
        ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", google_api_key=api_key),
        ChatGoogleGenerativeAI(model="gemini-2.5-pro", google_api_key=api_key),
        ]
    return primary.with_fallbacks(fallbacks)



