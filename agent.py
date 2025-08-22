# from __future__ import annotations

# import asyncio
# import logging
# import os
# from dataclasses import dataclass
# from typing import Optional

# from dotenv import load_dotenv
# from livekit import agents
# from livekit.agents import JobContext, WorkerOptions
# from livekit.agents.voice import Agent, AgentSession, RunContext
# from livekit.plugins import (
#     openai,
#     silero,
#     cartesia,
#     deepgram,
# )

# # Initialize environment variables
# load_dotenv(dotenv_path=".env")

# def load_instructions(filepath: str) -> str:
#     with open(filepath, "r") as file:
#         return file.read().strip()


# # Initialize logging
# logger = logging.getLogger("phone-assistant")
# logger.setLevel(logging.INFO)

# @dataclass
# class UserData:
#     """Store user data and state for the phone assistant."""
#     ctx: Optional[JobContext] = None

# RunContext_T = RunContext[UserData]

# class PhoneAssistant(Agent):
#     def __init__(self) -> None:
#         instructions = load_instructions("instructions.txt")  # Ensure this file is in the same folder
#         super().__init__(instructions=instructions)

#     async def on_enter(self) -> None:
#         """Called when the agent is first activated."""
#         logger.info("PhoneAssistant activated")
#         # Simple greeting (no menu options)
#         greeting = "Hello, thank you for calling. I'm your voice assistant. How can I help you today?"
#         await self.session.generate_reply(user_input=greeting)

# async def entrypoint(ctx: JobContext) -> None:
#     """
#     The main entry point for the phone assistant application.
#     """
#     await ctx.connect()
#     userdata = UserData(ctx=ctx)
#     session = AgentSession(
#         userdata=userdata,
#         stt=deepgram.STT(model="nova-3", language="multi"),
#         llm=openai.LLM(model="livestore-gpt-4o"),
#         tts=cartesia.TTS(model="sonic-2", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
#         vad=silero.VAD.load(),
#         max_tool_steps=3
#     )
#     phone_assistant = PhoneAssistant()
#     await session.start(room=ctx.room, agent=phone_assistant)

#     # Wait for the call to end (no transfer/DTMF setup needed)
#     disconnect_event = asyncio.Event()
#     @ctx.room.on("disconnected")
#     def on_room_disconnect(*args):
#         disconnect_event.set()
#     await disconnect_event.wait()

# if __name__ == "__main__":
#     agents.cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint,
#                                     agent_name="my-telephony-agent"))
























# livekit + call agent code -------------------------------------------------------------------------------------------


from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import JobContext, WorkerOptions, AgentSession, RoomInputOptions
from livekit.agents.voice import Agent, RunContext
from livekit.plugins import (
    openai,
    cartesia,
    deepgram,
    noise_cancellation,
    silero,
)
from livekit.plugins.turn_detector.multilingual import MultilingualModel

# Load environment variables
load_dotenv()

# Initialize logging
logger = logging.getLogger("call-assistant")
logger.setLevel(logging.INFO)

@dataclass
class UserData:
    """Store user data and state for the call assistant."""
    ctx: Optional[JobContext] = None

RunContext_T = RunContext[UserData]

def load_instructions(filepath: str) -> str:
    """Load agent instructions from a file."""
    with open(filepath, "r") as file:
        return file.read().strip()

class CallAssistant(Agent):
    """A voice agent for inbound call handling."""
    def __init__(self) -> None:
        instructions = load_instructions("instructions.txt")
        super().__init__(instructions=instructions)

    async def on_enter(self) -> None:
        """Called when the agent joins the room (call starts)."""
        logger.info("CallAssistant activated")
        greeting = "Hello! Thank you for calling. I am your voice assistant. How can I help you today?"
        await self.session.generate_reply(user_input=greeting)

async def entrypoint(ctx: JobContext) -> None:
    """Main function for handling inbound calls."""
    await ctx.connect()

    userdata = UserData(ctx=ctx)
    session = AgentSession(
        userdata=userdata,
        stt=deepgram.STT(model="nova-3", language="multi"),
        llm=openai.LLM(model="livestore-gpt-4o"),
        tts=cartesia.TTS(model="sonic-2", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
        max_tool_steps=3
    )

    call_assistant = CallAssistant()

    await session.start(
        room=ctx.room,
        agent=call_assistant,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),  # Optional: BVC for telephony
        ),
    )

    # Wait for call disconnect
    disconnect_event = asyncio.Event()

    @ctx.room.on("disconnected")
    def on_room_disconnect(*args):
        logger.info("Call ended")
        disconnect_event.set()

    await disconnect_event.wait()


if __name__ == "__main__":
    agents.cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="my-telephony-agent"
        )
    )
