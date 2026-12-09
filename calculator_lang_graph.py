from dotenv import load_dotenv
from langgraph.graph import START, END, StateGraph, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

load_dotenv()

# Stores checkpoints of the state in the memory
checkpointer = InMemorySaver()
# stores the state of the graph across multiple conversations
store = InMemoryStore()

# the graph goes like:
#                    |-> tools -> chatbot
# start -> chatbot -- 
#                    |-> END
# @tool lets langchain know that it's a tool LLM can use
@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers and return their product."""
    return a * b

tools = [multiply]
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools(tools)

# llm node
def chatbot(state: MessagesState):
    response = llm_with_tools.invoke(state['messages'])
    return {
        'messages': [response]
    }
#  tool node
tool_node = ToolNode(tools)

builder = StateGraph(MessagesState) # we used MessagesState instead of a custom state class because we want to keep track of the messages in the conversation
builder.add_node('chatbot', chatbot)
builder.add_node('tools', tool_node)

builder.add_edge(START, 'chatbot')
builder.add_conditional_edges('chatbot', tools_condition) # tools_condition is prebuilt check if it uses a tool, else END
builder.add_edge('tools', 'chatbot')

graph = builder.compile(
    checkpointer=checkpointer #we pass the checkpointer to save the state within one conv
)

# creating one thread
config = {
    'configurable': {
        'thread_id': 'conv-1'
    }
}

# Dummy example of store, and of course here we are only testing put and get
# In real context, our app needs to read from memory, and pass the data 
# to the LLM context.
# Note that we didn't need thread ID
store.put(
    ("user123", "preferences"), # namespace: as if it's the folder
    "programming_language", # key: as if it's the file
    {'language': 'python'} # value: file content
)

memory = store.get(
    ('user123', 'preferences'), 
    "programming_language"
)

print(memory.value)

result1 = graph.invoke({
    'messages': [
        {
            'role': 'user',
            'content': 'What is 5 multiplied by 3?'
        }
    ]
}, config=config)
print(result1['messages'][-1].content)
result2 = graph.invoke({
    'messages': [
        {
            'role': 'user',
            'content': 'What was the result of the previous question?'
        }
    ]
}, config=config)
print(result2['messages'][-1].content) # print the last message in the conversation.

# My questions and answers: 
# Q1. Why do we use @tool when we pass the tools to the model using llm.bind_tools(tools)?
# Ans: The @tool decorator turns the python function into a LangChain tool object 
# (including its name, description, in-out types)

# Q2. Who descripes the tool? (We used to do it manually)
# Ans: LangChain handles that. 

# Q3: Why didn't we register 'multiply' as a node in the graph? Is it because we want to put all tools in one node?
# Ans: Yes, we put all tools in one node because we want to have a single entry point for all tool calls.
# it's important to know the distinction between a tool and a node.
# Node: a step in the workflow
# Tool: a funcition that can be used in that step.

# ToolNode: acts as a tool executor. It examines the tool calls requested by the LLM and dispatches them to the appropriate Python functions.

# Previously (from scratch)	                Now (LangChain + LangGraph)
# Manually defined tool                     schemas	@tool
# Manually managed tool execution	        ToolNode
# Manually managed conversation updates	    MessagesState + add_messages
# Wrote routing logic ourselves	            tools_condition
# Manually connected workflow steps	        StateGraph

# Important distinction: 
# Checkpointer: saves the state of the graph within one conversation, 
# It doesn't remember anything about prev conversations.
# aka: across one thread

# Memory (store): Across multiple conversations, it remembers the state
