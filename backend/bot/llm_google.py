import os
from bot.prompts import SYSTEM_PROMPT
from bot.handlers import schedule_expert_call_handler

# Pipecat Google LLM service
from pipecat.services.google.llm import GoogleLLMService, GoogleLLMContext

# Google GenAI tool types (Pydantic models)
from google.genai.types import Tool, FunctionDeclaration, Schema, Type


def build_llm():
    # --- 1) Define a Gemini-style FunctionDeclaration (not OpenAI-style) ---
    schedule_fd = FunctionDeclaration(
        name="scheduleExpertCall",
        description="Book a follow-up call with a Miles Education CPA expert.",
        parameters=Schema(
            type=Type.OBJECT,
            properties={
                "name": Schema(type=Type.STRING, description="User name"),
                "phone": Schema(type=Type.STRING, description="Phone with country code if known"),
                "email": Schema(type=Type.STRING, description="Email address"),
                "preferred_time": Schema(type=Type.STRING, description="User's preferred time/date (free text)"),
                "timezone": Schema(type=Type.STRING, description="User timezone (e.g., Asia/Kolkata)"),
                "notes": Schema(type=Type.STRING, description="Any extra context"),
            },
            required=[],  # keep all optional for short calls
        ),
    )

    # --- 2) Wrap in a Google Tool, then serialize to dict for Pipecat's type hints ---
    tool_model = Tool(function_declarations=[schedule_fd])
    tool_dict = tool_model.model_dump()  # Pyright expects List[Dict], not Pydantic models

    # --- 3) Instantiate the Gemini LLM service with system prompt + tools ---
    llm = GoogleLLMService(
        api_key=os.environ["GOOGLE_API_KEY"],
        model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash-lite-preview-09-2025"),
        system_instruction=SYSTEM_PROMPT,
        tools=[tool_dict],  # pass dicts to satisfy Pipecat hints & Pydantic config
    )

    # Route function calls back into your Python tool handler
    llm.register_function("scheduleExpertCall", schedule_expert_call_handler)

    # --- 4) Provide matching context to the service (messages + tools) ---
    context = GoogleLLMContext(messages=[], tools=[tool_dict])

    return llm, context
