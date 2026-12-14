from datetime import datetime

from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver

from auth.domain.entities import User
from calling_agent.application.agent.tools import build_agent_tools
from calling_agent.infrastructure.container import BookingContainer
from calling_agent.infrastructure.llm.llm_client import build_chat_model
from core.config.config_manager import ConfigManager


def build_agent_for_user(user: User, privacy_consent: bool = False):
    container = BookingContainer()
    tools = build_agent_tools(user.user_id, container, privacy_consent)
    model = build_chat_model()

    base_prompt = ConfigManager.get("call_agent.system_prompt", "")
    current_local_date = datetime.now().astimezone().date().isoformat()
    system_prompt = (
        f"{base_prompt}\n\n"
        f"The current local date is {current_local_date}. Resolve relative dates "
        "such as today and tomorrow using this date; use YYYY-MM-DD only when "
        "calling a tool.\n\n"
        f"The active authenticated user is: {user.user_id} ({user.display_name})."
    )
    consent_status = (
        "The user has explicitly accepted the DHARMA confidentiality agreement to "
        "store their name, surname, age and package and link those details to the "
        "appointment."
        if privacy_consent
        else "The user has not explicitly accepted the DHARMA confidentiality and "
        "data-use agreement. Before asking for personal data, explain the agreement "
        "and ask for explicit acceptance."
    )
    system_prompt = f"{system_prompt}\n\n{consent_status}"

    return create_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        checkpointer=MemorySaver(),
    )