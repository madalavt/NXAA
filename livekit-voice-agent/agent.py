from dotenv import load_dotenv

from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io, llm, function_tool, RunContext
from livekit.plugins import (
    openai,
    noise_cancellation,
)
from livekit.plugins import aws
import boto3
import asyncio
import aiohttp
from typing import Any
import json


@function_tool()
async def queryKnowledgeBaseTool(
    context: RunContext,
    query: str,
) -> dict[str, Any]:
    """Gets context from the Allstate auto policy document to answer general questions about coverages, exclusions, and definitions.
    
    Args:
        query: The user's question about their auto policy coverage or definitions.
    """
    print(f"Querying Knowledge Base: {query}")
    
    try:
        # Initialize boto3 client for bedrock-agent-runtime
        bedrock_client = boto3.client('bedrock-agent-runtime', region_name='us-east-1')
        
        # Use the knowledge base ID from test.py
        knowledge_base_id = "PZM571IYPX"
        
        # Query the knowledge base
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: bedrock_client.retrieve(
                knowledgeBaseId=knowledge_base_id,
                retrievalConfiguration={
                    'vectorSearchConfiguration': {
                        'numberOfResults': 3  # Get top 3 relevant chunks
                    }
                },
                retrievalQuery={
                    'text': query
                }
            )
        )
        
        # Format the results as a list of text contexts
        contexts = [r['content']['text'] for r in response['retrievalResults']]
        print(f"Retrieved {len(contexts)} contexts from KB.")
        
        if not contexts:
            return {
                "retrieved_contexts": [],
                "message": "I couldn't find specific information about that in the policy document."
            }
        
        return {"retrieved_contexts": contexts}
        
    except Exception as e:
        print(f"Error querying Knowledge Base: {e}")
        return {"error": f"Error communicating with Knowledge Base: {str(e)}"}


@function_tool()
async def getPolicyDetailsTool(
    context: RunContext,
    policy_number: str,
) -> dict[str, Any]:
    """Fetches a specific user's policy details (like effective date, coverages, claims) using their policy number.
    
    Args:
        policy_number: The policy number or ID to lookup the policy details.
    """
    # Normalize policy number
    normalized_policy_number = _normalize_policy_number(policy_number)
    if(not normalized_policy_number or len(normalized_policy_number)  < 9):
        return {"error": "Invalid policy number format. Please provide a valid policy number."}
    try:
        async with aiohttp.ClientSession() as session:
            api_url = "https://dvgcwjux4k.execute-api.us-east-1.amazonaws.com/prod/lookup"
            
            # Use GET request with query parameters
            params = {"policy_number": normalized_policy_number}
            
            async with session.get(api_url, params=params) as response:
                if response.status == 200:
                    api_response = await response.json()
                    print(f"GET API Response: {api_response}")
                    # Handle AWS Lambda response format
                    if 'body' in api_response and isinstance(api_response['body'], str):
                        return json.loads(api_response['body'])
                    else:
                        return api_response
                else:
                    return {"error": f"API call failed with status {response.status}"}
                    
    except Exception as e:
        return {"error": f"Failed to fetch policy details: {str(e)}"}

def _normalize_policy_number(raw_text: str) -> str:
    """
    Converts ASR word output like "a-b-c-one-two-three-four-five"
    into the format "ABC12345".
    If the raw_text is already in the correct format (no spaces or dashes), return as-is.
    """
    # If raw_text has no spaces or dashes, return it as-is
    if " " not in raw_text and "-" not in raw_text:
        return raw_text
    
    word_to_digit = {
        "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "oh": "0"
    }
    
    parts = raw_text.lower().split("-")
    letters = []
    digits = []
    
    for part in parts:
        if part in word_to_digit:
            digits.append(word_to_digit[part])
        elif len(part) == 1 and part.isalpha():
            letters.append(part.upper())
    
    # Return normalized format if we have 3 letters and 5 digits
    return ''.join(letters) + ''.join(digits)
load_dotenv(".env.local")
default_system_prompt = (
                "You are a helpful and friendly Allstate insurance voice assistant. "
                "You can answer general questions about auto policy coverages by using the 'queryKnowledgeBaseTool'. "
                "You can also look up specific policy details for a user with the 'getPolicyDetailsTool'. "
                "When reading policy numbers, please read each digit individually, separated by pauses. For example, order #ABC1234 should be read as 'policy number a-b-c-one-two-three-four' rather than 'policy number abc one thousand two hundred thirty-four'."
                "If the user asks for specific details (like 'my claims' or 'my effective date'), "
                "you MUST ask them for their policy number if you don't have it."
            )
class Assistant(Agent):
    def __init__(self, tools: list[llm.FunctionTool | llm.RawFunctionTool]) -> None:
        super().__init__(instructions=default_system_prompt, tools=tools)

server = AgentServer()

@server.rtc_session()
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
    llm=aws.realtime.RealtimeModel(),
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(tools=[queryKnowledgeBaseTool , getPolicyDetailsTool]),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: noise_cancellation.BVCTelephony() if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP else noise_cancellation.BVC(),
            ),
        ),
    )



if __name__ == "__main__":
    agents.cli.run_app(server)