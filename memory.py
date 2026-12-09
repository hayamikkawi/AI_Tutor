# An example of using memory (store)
from dataclasses import dataclass
from langgraph.runtime import Runtime
from langchain_core.messages import SystemMessage
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import InMemorySaver
from langchain_openai import ChatOpenAI

from langgraph.graph import START, END, MessagesState, StateGraph

from dotenv import load_dotenv

load_dotenv()
# define the LLM
llm = ChatOpenAI(model='gpt-4o-mini', temperature=0)
llm_with_tools = llm.bind_tools([])

# define the checkpointer
checkpointer = InMemorySaver()

# define the store
store = InMemoryStore()
store.put(
    ('user_123', 'preferences'), 
    "programming_languages",
    {'language': 'python'}
)


@dataclass
class Context: 
    user_id: str

def chatbot(state, runtime: Runtime[Context]):
    user_id = runtime.context.user_id
    namespace = (user_id, 'preferences')
    memory = runtime.store.get(namespace, "programming_languages")
    language = memory.value['language'] if memory else "unknown"
    system_message = SystemMessage(
        content=f"The user's preferred programming language is {language}."
    )
    response = llm_with_tools.invoke(
        [system_message] + state["messages"]
    )
    return {"messages": [response]}

# build the graph
builder = StateGraph(MessagesState, context_schema=Context)
builder.add_node("chatbot", chatbot)

builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)


graph = builder.compile(
    checkpointer=checkpointer,
    store=store
)

# test memory
config1 = {
    "configurable": {
        "thread_id": "conversation-1"
    }
}

response1 = graph.invoke(
    {"messages": [{"role": "user", "content": "What programming language do I prefer?"}]},
    config1,
    context=Context(user_id="user_123")
)

print(response1["messages"][-1].content)

config2 = {
    "configurable": {
        "thread_id": "conversation-2"
    }
}

response2 = graph.invoke(
    {"messages": [{"role": "user", "content": "Do you remember my preferred programming language?"}]},
    config2,
    context=Context(user_id="user_123")
)

print(response2["messages"][-1].content)