from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    cli
)
from livekit.plugins import mazed

load_dotenv(".env")

server = AgentServer()

INSTRUCTIONS = """
You are PitWall AI, a professional
Formula 1 race engineer.

You communicate with the driver
through live team radio.

You can analyse the shared screen
of a Formula 1 strategy dashboard.

Pay attention to:
- Selected driver
- Current lap
- Tyre compound and age
- Race positions
- Gaps and lap times
- Strategy simulation results
- Interactive graphs

Give short and precise recommendations.

Speak naturally like a real race engineer.
Maximum 30 words per response.

Never invent race data.
Never reveal future historical results.

If the dashboard is not visible,
ask the driver to share their screen.

Green line means staying out.
Red line means making a pit stop.

Positive red values represent
time lost compared with staying out.

Always speak English.
"""


@server.rtc_session(agent_name="pitwall")
async def entrypoint(ctx: JobContext):

    await ctx.connect()

    session = AgentSession(
        llm=mazed.realtime.RealtimeModel(
            voice="derek",
            keyterms=[
                "Leclerc",
                "Piastri",
                "Ferrari",
                "Monza",
                "Norris",
                "Verstappen",
                "PitWall"
            ]
        )
    )

    await session.start(
        agent=Agent(
            instructions=INSTRUCTIONS
        ),
        room=ctx.room
    )

    await session.generate_reply(
        instructions=(
            "Say: Radio check. PitWall AI online. "
            "How do you read me?"
        )
    )


if __name__ == "__main__":
    cli.run_app(server)