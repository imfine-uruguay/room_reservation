from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from openai import APIError
from rich.align import Align
from rich.console import Console, Group
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.text import Text
from sqlalchemy.exc import SQLAlchemyError

from auth.application.auth_service import AuthService
from auth.domain.exceptions import InvalidCredentialsError
from auth.infrastructure.static_auth_repository import StaticAuthRepository
from calling_agent.application.agent.graph_builder import build_agent_for_user
from calling_agent.application.agent.responses import extract_agent_reply
from core.logging.logger import setup_logger
from utils.database.init_db import init_db

logger = setup_logger(__name__)
console = Console()


def _login():
    auth_service = AuthService(StaticAuthRepository())
    pixels = (
        "......CC......",
        "......CC......",
        "....CCCCCC....",
        "...CCCCCCCC...",
        "..CCCCCCCCCC..",
        ".CCCCCCCCCCCC.",
        "CCCCCCCCCCCCCC",
        "CCCYYCCCCYYCCC",
        "CCCCCCCCCCCCCC",
        ".CCCCCWWWWCCC.",
        "..CCCCCCCCCC..",
        ".CC.CCCCCC.CC.",
        "...CC....CC...",
        "...CC....CC...",
        "..CCC....CCC..",
    )
    colors = {"C": "#E6192E", "Y": "#F4F4F6", "W": "#FFFFFF"}
    art = Text()
    for row in pixels:
        for pixel in row:
            art.append("██" if pixel != "." else "  ", style=colors.get(pixel))
        art.append("\n")

    console.print(
        Panel(
            Group(
                Align.center(art),
                Align.center(Text("DHARMA · AGENDA DE PRODUCCIÓN", style="bold white")),
            ),
            border_style="#E6192E",
            padding=(1, 3),
        )
    )
    console.print(
        Panel(
            "Ingresa para consultar disponibilidad, agendar una cita o gestionar tu agenda.",
            title="[bold]Bienvenido[/]",
            border_style="#E6192E",
        )
    )
    while True:
        username = Prompt.ask("[bold #E6192E]Usuario[/]").strip()
        password = Prompt.ask(
            "[bold #E6192E]Contraseña[/]", password=True
        ).strip()
        try:
            user = auth_service.login(username, password)
            console.print(f"\n[bold green]Bienvenido, {user.display_name}![/]\n")
            return user
        except InvalidCredentialsError:
            console.print(
                "[bold red]Usuario o contraseña incorrectos. Intenta de nuevo.[/]\n"
            )


def _chat_loop(agent, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    console.print(
        Panel(
            "¿En qué puedo ayudarte? Escribe [bold]salir[/] para terminar.",
            title="[bold #E6192E]Agenda conectada[/]",
            border_style="#E6192E",
        )
    )
    while True:
        try:
            user_input = Prompt.ask("[bold green]You[/]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Conversación terminada. ¡Hasta pronto![/]")
            return
        if user_input.lower() in {"exit", "quit", "salir"}:
            console.print("[dim]Conversación terminada. ¡Hasta pronto![/]")
            return
        if not user_input:
            continue

        console.print(
            Panel(Markdown(user_input), title="[bold green]You[/]", border_style="green")
        )
        try:
            with console.status(
                "[bold bright_cyan]The assistant is thinking...[/]", spinner="dots"
            ):
                result = agent.invoke(
                    {"messages": [HumanMessage(content=user_input)]}, config=config
                )
        except (APIError, SQLAlchemyError, GraphRecursionError):
            logger.exception("Agent request failed for thread %s", thread_id)
            console.print(
                Panel(
                    "The assistant couldn't complete that request. Please try again.",
                    title="[bold red]Request failed[/]",
                    border_style="red",
                )
            )
            continue

        reply = extract_agent_reply(result.get("messages", []) or [])
        if reply is None:
            logger.error("Agent returned no user-facing response for thread %s", thread_id)
            console.print(
                Panel(
                    "I couldn't prepare a reply this time. Please try again.",
                    title="[bold yellow]No response[/]",
                    border_style="yellow",
                )
            )
            continue
        console.print(
            Panel(
                Markdown(reply),
                title="[bold #E6192E]SECRETARÍA DHARMA[/]",
                border_style="#E6192E",
                padding=(1, 2),
            )
        )


def main():
    try:
        init_db()
        user = _login()
        privacy_consent = Confirm.ask(
            "¿Autorizas a DHARMA a almacenar nombre, apellido, edad y paquete "
            "para identificarte y vincularlos a tus citas?",
            default=False,
        )
        if not privacy_consent:
            console.print("[bold red]Se requiere consentimiento para continuar.[/]")
            return
        agent = build_agent_for_user(user, privacy_consent=True)
        _chat_loop(agent, thread_id=user.user_id)
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Goodbye![/]")


if __name__ == "__main__":
    main()
