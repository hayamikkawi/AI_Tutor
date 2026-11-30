# This file is aimed to understand the agent-loop, state, and memory 
# State is the source of truth for a task that is currrently happening
# It's structured such that it influences the agent loop and allows the system
# to keep a structured form of the ongoing task instead of messy logs.

import os 
from dotenv import load_dotenv
from openai import OpenAI
import json

state = {
    "task": "Find and summarize 5 research papers about RAG",
    "papers_found": [], 
    "papers_summarised": [], 
    "status": "not_started"
}

def add_paper(state, paper): 
    state['papers_found'].append(paper)

def summarize_paper(state, paper):
    state['summarized_paper'].append(paper)
# ########################################
load_dotenv()
concept_state = {
    "user_query": "Research Agentic AI concepts", 
    "concepts": [], 
    "target_number": 5, 
    "status": "in_progress"
}

# simulate search (in a real agent, it will use a search tool)
def search_concepts(query, already_found):

    all_concepts = [
        "Tool calling",
        "Agentic workflows",
        "State management",
        "Memory",
        "Planning"
    ]

    return [
        concept for concept in all_concepts
        if concept not in already_found
    ][:2]

# Define the tools available to the agent.
tools = [
    {
        "type": "function", 
        "name": "search_concepts", 
        "description": "Search for concepts related to a query.", 
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
            },
            "required": ["query"],
            "additionalProperties": False
        },
        "strict": True
    }
]
available_tools = {
    "search_concepts": search_concepts
}

# Define the instructions
instructions = """
You are a research assistant.
Your task is to collect five concepts about the
user's requested topic.

You have access to a search_concepts tool.

Rules:
1. Examine the current state before deciding what to do.
2. If fewer than five concepts have been collected,
   call search_concepts.
3. Continue until five concepts have been collected.
4. Once five concepts are available, provide a
   concise summary of the concepts.
"""

# # update state
# def collect_concepts(state):
#     # as if it took the query and did a search
#     results = search_concepts(state['user_query'], state['concepts'])
#     state['concepts'].extend(results)
#     return state

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = "gpt-4o-mini"
conversation = client.conversations.create()

def run_agent(state): 
    response = client.responses.create(
        model=MODEL,
        instructions=instructions,
        input="Current State:" + json.dumps(state),
        tools=tools,
        conversation=conversation.id,
    )
    for step in range(10):
        print(f"Step {step + 1}:")
        # check for function calls in the response
        function_calls = [item for item in response.output if item.type == "function_call"]
        print(f"Function calls: {function_calls}")
        # if no calls, the model has responded
        if not function_calls:
            if len(state['concepts']) >= state['target_number']:
                state['status'] = "completed"
            else: 
                state['status'] = 'in_progress'
            print(response.output_text)
            return state
        tool_outputs = []
        for call in function_calls: 
            tool_name = call.name
            if tool_name not in available_tools: 
                raise ValueError(f"Unknown tool: {tool_name}")
            arguments = json.loads(call.arguments)
            if tool_name == "search_concepts":
                results = search_concepts(arguments['query'], state['concepts'])
                state['concepts'].extend(results)
                tool_outputs.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(results)
                })
        # Send tool results and updated state back to the LLM
        tool_outputs.append({
            "role": "user",
            "content": (
                "Here is the updated task state: "
                + json.dumps(state)
                + ". Continue the task according to your instructions."
            )
        })
        response = client.responses.create(
            model=MODEL,
            conversation=conversation.id,
            instructions=instructions,
            input=tool_outputs,
            tools=tools,
            parallel_tool_calls=False
        )
    state["status"] = "needs_review"
    return state


final_state = run_agent(concept_state)
print(final_state)