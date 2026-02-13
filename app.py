import streamlit as st
import json
import difflib
import re
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict

# --- 1. KNOWLEDGE BASE ARCHITECTURE (ONTOLOGY) ---
# Structured data dictionary representing the cafe's domain entities.
MENU_DB = [
    {"item_id": "001", "name": "Nitro Cold Brew", "price": 5.50, "category": "Coffee", "dietary_tags": ["V", "GF"], "description": "Nitrogen-infused cold brew with a creamy, stout-like texture."},
    {"item_id": "002", "name": "Molecular Avo Toast", "price": 12.00, "category": "Food", "dietary_tags": ["V"], "description": "Sourdough with smashed avocado and spherified balsamic pearls."},
    {"item_id": "003", "name": "Cortado", "price": 4.00, "category": "Coffee", "dietary_tags": ["GF"], "description": "Espresso mixed with a roughly equal amount of warm milk."},
    {"item_id": "004", "name": "Matcha Latte", "price": 6.00, "category": "Tea", "dietary_tags": ["GF"], "description": "High-grade ceremonial matcha whisked with oat milk."},
    {"item_id": "005", "name": "Sous-Vide Egg Bites", "price": 7.50, "category": "Food", "dietary_tags": ["GF", "Keto"], "description": "Velvety egg bites cooked at precise low temperatures."},
    {"item_id": "006", "name": "Lavender Haze Fog", "price": 5.00, "category": "Tea", "dietary_tags": ["GF"], "description": "Earl Grey tea, lavender syrup, and steamed almond milk."},
    {"item_id": "007", "name": "Blueberry Scone", "price": 3.50, "category": "Pastry", "dietary_tags": [], "description": "Freshly baked with organic blueberries and lemon zest."},
    {"item_id": "008", "name": "Double Espresso", "price": 3.00, "category": "Coffee", "dietary_tags": ["V", "GF"], "description": "Standard double shot of our house single-origin bean."},
    {"item_id": "009", "name": "Caprese Panini", "price": 11.00, "category": "Food", "dietary_tags": [], "description": "Mozzarella, tomato, and basil pesto on ciabatta."},
    {"item_id": "010", "name": "Kombucha on Tap", "price": 6.50, "category": "Drink", "dietary_tags": ["V", "GF", "Probiotic"], "description": "Locally fermented, rotating seasonal flavors."}
]

# Indexing for O(1) lookup
MENU_INDEX = {item["name"].lower(): item for item in MENU_DB}
MENU_NAMES = [item["name"] for item in MENU_DB]

# --- 2. NLP ENGINE & FUZZY LOGIC ---

def get_fuzzy_match(user_query: str, possibilities: List[str], cutoff: float = 0.6) -> Optional[str]:
    """
    Implements Levenshtein Distance via difflib to find the closest menu item 
    matching the user's input. Handles typographic errors.
    """
    matches = difflib.get_close_matches(user_query, possibilities, n=1, cutoff=cutoff)
    return matches[0] if matches else None

def extract_entities(user_input: str):
    """
    Heuristic extraction of Quantity and Item Name.
    Regex looks for digits; Fuzzy matcher looks for menu items.
    """
    # 1. Extract Quantity (Default to 1 if not found)
    qty_match = re.search(r'\b(\d+)\b', user_input)
    quantity = int(qty_match.group(1)) if qty_match else 1
    
    # 2. Extract Potential Item Name (remove the number and clean up)
    clean_input = re.sub(r'\b\d+\b', '', user_input).strip()
    
    # Attempt to match the whole phrase or parts of it
    detected_item_name = get_fuzzy_match(clean_input, MENU_NAMES)
    
    # Fallback: Check if any menu item name is a substring of the input
    if not detected_item_name:
        for name in MENU_NAMES:
            if name.lower() in clean_input.lower():
                detected_item_name = name
                break
                
    return quantity, detected_item_name

def determine_intent(user_input: str) -> str:
    """
    Deterministic State Machine for Intent Classification.
    """
    user_input = user_input.lower()
    
    if any(x in user_input for x in ["hello", "hi", "hey", "start"]):
        return "GREETING"
    elif any(x in user_input for x in ["menu", "list", "options", "what do you have"]):
        return "QUERY_MENU"
    elif any(x in user_input for x in ["cart", "basket", "checkout", "bill", "total"]):
        return "CHECKOUT"
    elif any(x in user_input for x in ["clear", "reset", "restart"]):
        return "RESET"
    else:
        return "ORDER_PROCESSING"

# --- 3. STATE MANAGEMENT ---

def initialize_session_state():
    """
    Initializes the persistence layer (st.session_state) for dialogue history and cart.
    """
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Welcome to the Neural Cafe. I am Barista Bot. type **'Menu'** to see our offerings, or simply tell me what you'd like (e.g., '2 nitro brews')."}
        ]
    if "cart" not in st.session_state:
        st.session_state.cart = [] # List of dicts: {'item': item_obj, 'qty': int}

def add_to_cart(item_name: str, qty: int):
    item = MENU_INDEX[item_name.lower()]
    st.session_state.cart.append({"item": item, "qty": qty})
    return item

def get_cart_total():
    return sum(entry['item']['price'] * entry['qty'] for entry in st.session_state.cart)

def format_currency(amount):
    return f"${amount:.2f}"

# --- 4. UI/UX HEURISTICS (MOBILE OPTIMIZATION) ---

def main():
    st.set_page_config(page_title="Neural Cafe", page_icon="☕", layout="centered")
    
    # CSS injection for better mobile rendering
    st.markdown("""
        <style>
        .stTextInput > div > div > input { font-size: 16px; } 
        </style>
        """, unsafe_allow_html=True)

    st.title("☕ Neural Cafe")
    
    initialize_session_state()

    # Display Chat History
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat Input Interface
    if prompt := st.chat_input("What can I get for you?"):
        
        # 1. User Message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 2. Process Intent
        intent = determine_intent(prompt)
        response_text = ""

        if intent == "GREETING":
            response_text = "Hello! I am ready to process your caffeine intake. You can ask for the **menu** or place an order directly."
            
        elif intent == "QUERY_MENU":
            response_text = "**Micro-Lot Menu:**\n\n"
            for item in MENU_DB:
                tags = f"({', '.join(item['dietary_tags'])})" if item['dietary_tags'] else ""
                response_text += f"• **{item['name']}** {tags} — {format_currency(item['price'])}\n"
                
        elif intent == "RESET":
            st.session_state.cart = []
            st.session_state.messages = []
            st.rerun()

        elif intent == "CHECKOUT":
            if not st.session_state.cart:
                response_text = "Your cart is currently empty state (Null)."
            else:
                total = get_cart_total()
                response_text = "### 🧾 Receipt Generation\n"
                for entry in st.session_state.cart:
                    line_total = entry['item']['price'] * entry['qty']
                    response_text += f"- {entry['qty']}x {entry['item']['name']} ... {format_currency(line_total)}\n"
                response_text += f"\n**Total: {format_currency(total)}**"

        elif intent == "ORDER_PROCESSING":
            qty, item_name = extract_entities(prompt)
            
            if item_name:
                added_item = add_to_cart(item_name, qty)
                response_text = f"✅ Confirmed. Added **{qty}x {added_item['name']}** to your cart state."
            else:
                response_text = "I could not resolve that entity against the Knowledge Base. Did you mean *Cortado* or *Nitro Cold Brew*? Please check the menu."

        # 3. Assistant Response
        with st.chat_message("assistant"):
            st.markdown(response_text)
        
        st.session_state.messages.append({"role": "assistant", "content": response_text})

if __name__ == "__main__":
    main()
