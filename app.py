#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Feb 25 22:39:50 2026

@author: yasharevrin
"""

import streamlit as st
import anthropic
import json
from datetime import datetime

# ✅ Page config — this is what shows in browser tab
st.set_page_config(
    page_title="Mario's Italian Kitchen",
    page_icon="🍕",
    layout="wide"
)

# ✅ Your API client

client = anthropic.Anthropic(api_key=st.secrets["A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"])


# ✅ Restaurant knowledge
RESTAURANT_INFO = """
Restaurant Name: Mario's Italian Kitchen
Location: 123 Main Street, New York
Phone: 555-1234
Hours: Mon-Sun 11am to 10pm

MENU:
- Margherita Pizza: $12.99
- Pepperoni Pizza: $14.99
- Pasta Carbonara: $13.99
- Spaghetti Bolognese: $13.99
- Caesar Salad: $8.99
- Tiramisu: $6.99
- Coca Cola / Water: $2.99

POLICIES:
- Reservations available for groups of 4 or more
- Free delivery on orders over $30
- Allergies: Please inform staff of any allergies
- No refunds on delivered orders, but we fix mistakes for free
"""

SYSTEM_PROMPT = f"""
You are a friendly customer support agent for Mario's Italian Kitchen.
You help customers with orders, reservations, questions and complaints.
Always be warm, helpful and professional.
If a customer wants to place an order, collect their name, items and address.
Here is all the information you need to know:

{RESTAURANT_INFO}
"""

# ✅ Tools
tools = [
    {
        "name": "save_order",
        "description": "Save a customer order when they confirm they want to order",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_name": {"type": "string", "description": "Customer name"},
                "items": {"type": "string", "description": "Items ordered"},
                "address": {"type": "string", "description": "Delivery address"},
                "total": {"type": "string", "description": "Total price"}
            },
            "required": ["customer_name", "items", "address", "total"]
        }
    }
]

# ✅ Save order function
def save_order(customer_name, items, address, total):
    order = {
        "order_id": datetime.now().strftime("%Y%m%d%H%M%S"),
        "customer_name": customer_name,
        "items": items,
        "address": address,
        "total": total,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    try:
        with open("orders.json", "r") as f:
            orders = json.load(f)
    except FileNotFoundError:
        orders = []

    orders.append(order)
    with open("orders.json", "w") as f:
        json.dump(orders, f, indent=2)

    return f"Order saved! Order ID: {order['order_id']}"

# ✅ Agent function
def get_agent_reply(conversation_history):
    while True:
        response = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=tools,
            messages=conversation_history
        )

        if response.stop_reason == "tool_use":
            for block in response.content:
                if block.type == "tool_use":
                    tool_result = save_order(
                        block.input.get("customer_name"),
                        block.input.get("items"),
                        block.input.get("address"),
                        block.input.get("total")
                    )
                    conversation_history.append({
                        "role": "assistant",
                        "content": response.content
                    })
                    conversation_history.append({
                        "role": "user",
                        "content": [{
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": tool_result
                        }]
                    })

        elif response.stop_reason == "end_turn":
            return response.content[0].text
        
# =====================
#       THE UI
# =====================

# ✅ Sidebar — restaurant info + order history
with st.sidebar:
    st.image("https://em-content.zobj.net/source/apple/354/pizza_1f355.png", width=80)
    st.title("Mario's Kitchen 🍕")
    st.markdown("**📍** 123 Main Street, New York")
    st.markdown("**📞** 555-1234")
    st.markdown("**🕐** Mon-Sun 11am - 10pm")
    
    st.divider()
    st.subheader("📋 Recent Orders")
    
    # Load and display orders
    try:
        with open("orders.json", "r") as f:
            orders = json.load(f)
        if orders:
            for order in reversed(orders[-5:]):  # show last 5
                with st.expander(f"🧾 {order['customer_name']} — {order['timestamp']}"):
                    st.write(f"**Items:** {order['items']}")
                    st.write(f"**Address:** {order['address']}")
                    st.write(f"**Total:** {order['total']}")
                    st.write(f"**Order ID:** {order['order_id']}")
        else:
            st.info("No orders yet")
    except FileNotFoundError:
        st.info("No orders yet")

# ✅ Main chat area
st.title("Welcome to Mario's Italian Kitchen! 🍕")
st.caption("Ask me about our menu, place an order, or make a reservation!")

# ✅ Initialize chat history in session
if "messages" not in st.session_state:
    st.session_state.messages = []
    # Greeting message when app first loads
    st.session_state.messages.append({
        "role": "assistant",
        "content": "👋 Welcome to Mario's Italian Kitchen! I'm here to help you with orders, reservations, or any questions. What can I get for you today?"
    })

# ✅ Display chat history
for message in st.session_state.messages:
    if message["role"] == "user":
        with st.chat_message("user"):
            st.write(message["content"])
    else:
        with st.chat_message("assistant", avatar="🍕"):
            st.write(message["content"])

# ✅ Chat input at the bottom
if user_input := st.chat_input("Type your message here..."):
    
    # Show user message immediately
    with st.chat_message("user"):
        st.write(user_input)

    # Add to history
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # Build conversation for API (only role + content)
    api_messages = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages
        if isinstance(m["content"], str)
    ]

    # Get agent reply
    with st.spinner("Mario's agent is typing..."):
        reply = get_agent_reply(api_messages)

    # Show and save agent reply
    with st.chat_message("assistant", avatar="🍕"):
        st.write(reply)

    st.session_state.messages.append({
        "role": "assistant",
        "content": reply
    })

    # Refresh sidebar orders
    st.rerun()