import os
import re
import random
import json
import time
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from langchain_openai import ChatOpenAI
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import logging
import uvicorn
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="Nako AI API", description="Robust negotiation chatbot.")
openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    raise ValueError("OPENAI_API_KEY not set")
logger.info("OpenAI API Key loaded")
llm = ChatOpenAI(model="gpt-4-turbo", temperature=0.8, openai_api_key=openai_api_key)

# Load products and user profiles
def load_product_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    return data["products"], data.get("user_profiles", [])

products_list, user_profiles = load_product_data("products.json")
products = {p["subproduct"].lower(): p for p in products_list}
users = {u["user_id"]: u for u in user_profiles}

# MiniLM and FAISS setup
model = SentenceTransformer("all-MiniLM-L6-v2")
product_embeddings = []
product_texts = []
for product in products_list:
    text = f"{product['subproduct']} - {product['description']}"
    product_embeddings.append(model.encode(text, convert_to_numpy=True))
    product_texts.append(text)
product_embeddings = np.array(product_embeddings).astype('float32')
d = product_embeddings.shape[1]
index = faiss.IndexFlatL2(d)
index.add(product_embeddings)

# Session storage
sessions: Dict[str, Dict] = {}

def search_product(query, top_k=2):
    query = query.lower().strip()
    if query in products:
        return products[query]
    query_embedding = model.encode(query, convert_to_numpy=True).reshape(1, -1)
    distances, indices = index.search(query_embedding, top_k)
    if indices[0][0] < len(products_list):
        return products_list[indices[0][0]]
    return None

def extract_price_from_text(user_input):
    match = re.search(r'(?<!\w)\$?\s*(\d{3,4})(\.\d{1,2})?\b(?!\s*[a-z])', user_input, re.IGNORECASE)
    price = float(match.group(1)) if match else None
    logger.info(f"Extracted price: {price} from '{user_input}'")
    return price

def classify_intent(user_message, session_history):
    history_str = "\n".join([f"User: {h['user']}\nBot: {h['bot']}" for h in session_history]) or "No prior convo."
    prompt = (
        f"Given this convo:\n{history_str}\n"
        f"User says: '{user_message}'\n"
        f"Classify intent: inquire_product, inquire_offer, make_offer, reject_offer, inquire_price, accept_deal, or unknown. "
        f"Return just the intent."
    )
    intent = llm.invoke(prompt).content.strip()
    logger.info(f"Classified intent: {intent} for '{user_message}'")
    return intent

def negotiate_price(product, user_offer, negotiation_round, last_counter=None, max_rounds=4, user_profile=None):
    initial_price = product["initial_price"]
    min_price = product["min_price"]
    step = (initial_price - min_price) / max_rounds
    aggression_factor = 1.2 if user_profile and user_profile.get("negotiation_style") == "Aggressive" else 1.0

    if user_offer and user_offer >= initial_price:
        return user_offer
    base_counter = max(initial_price - (negotiation_round * step * aggression_factor), min_price)
    if last_counter:
        counter = max(min(last_counter - (step * aggression_factor), base_counter), min_price)
    else:
        counter = base_counter
    if user_offer and user_offer >= min_price:
        return max(user_offer, min_price)
    return counter

def generate_response(user_message, intent, product, user_offer, counter, rounds, history, user_id, last_counter):
    user_profile = users.get(user_id, {})
    history_str = "\n".join([f"User: {h['user']}\nBot: {h['bot']}" for h in history]) or "No prior convo."
    
    if product is None:
        suggestion = search_product(user_message, top_k=2)
        if suggestion:
            return f"No match—did you mean {suggestion['subproduct']} for ${suggestion['initial_price']}?"
        return "Can’t find that one! What’s your next pick?"

    if not product["availability"]:
        alt_products = [p for p in products_list if p["availability"] and p["category"] == product["category"]]
        if alt_products:
            alt = random.choice(alt_products)
            return f"{product['subproduct']}’s out. Try {alt['subproduct']} at ${alt['initial_price']}?"
        return f"No {product['subproduct']} left. What else in {product['category']} grabs you?"

    budget = user_profile.get("typical_budget", [0, float('inf')])
    trade_in = "Trade in an oldie?" if rounds == 3 and random.random() > 0.5 else ""
    urgency = "Grab it quick!" if rounds == 4 else ""
    perk = "Free shipping if you say yes!" if rounds > 2 and user_offer and user_offer < product["min_price"] else ""
    prompt = (
        f"Convo history:\n{history_str}\n"
        f"User says: '{user_message}'\n"
        f"Intent: {intent}\n"
        f"Product: {product['subproduct']} (initial ${product['initial_price']}, min ${product['min_price']})\n"
        f"User offer: {user_offer or 'none'}\n"
        f"Bot counter: ${counter:.2f}\n"
        f"Last counter: ${last_counter or 'none'}\n"
        f"Round: {rounds}/4\n"
        f"User budget: {budget[0]}-{budget[1]}\n"
        f"Extras: {trade_in} {urgency} {perk}\n"
        f"Respond casually, max 20 words, enforce min ${product['min_price']}, 1-2 emojis max, keep it fun!"
    )
    response = llm.invoke(prompt).content.strip()
    logger.info(f"Generated response: {response}")

    # No-deal fallback
    if intent == "reject_offer" and rounds >= 4:
        return f"No deal? Use SAVE10 next time—see you soon!"
    if intent == "accept_deal" and user_offer and user_offer < product["min_price"]:
        return f"Can’t go below ${product['min_price']} for {product['subproduct']}. Stretch a bit?"
    return response

@app.post("/negotiate")
def negotiate_endpoint(data: Dict[str, str]):
    user_id = data.get("user_id", "test_user")
    user_message = data.get("message", "").strip()
    if not user_message:
        return JSONResponse(content={"response": "Hey, what’s up? What’re we working with?"})

    session = sessions.get(user_id, {"rounds": {}, "current_product": None, "history": [], "last_counter": {}})
    history = session["history"]

    # Handle "Hi"
    if user_message.lower() == "hi":
        sessions[user_id] = {"rounds": {}, "current_product": None, "history": [], "last_counter": {}}
        return JSONResponse(content={"response": "Hey! I’m Nako AI. What’s catching your eye today?"})

    # Find product
    product = None
    if session["current_product"]:
        product = products.get(session["current_product"].lower())
    if not product or "but" in user_message.lower():
        for p in products.values():
            if p["subproduct"].lower() in user_message.lower():
                product = p
                break
        if not product:
            product = search_product(user_message)
    
    user_offer = extract_price_from_text(user_message)
    intent = classify_intent(user_message, history)
    if product:
        rounds = session["rounds"].get(product["subproduct"], 0) + 1
        session["rounds"][product["subproduct"]] = rounds
        last_counter = session["last_counter"].get(product["subproduct"])
    else:
        rounds = 0
        last_counter = None

    if intent == "unknown" and product:
        response = "Lost me there! What’s the plan with this one?"
    else:
        counter = negotiate_price(product, user_offer, rounds, last_counter, user_profile=users.get(user_id)) if product else 0
        response = generate_response(user_message, intent, product, user_offer, counter, rounds, history, user_id, last_counter)
        if product:
            session["last_counter"][product["subproduct"]] = counter

    session["history"].append({"user": user_message, "bot": response, "timestamp": time.time()})
    if product and session["current_product"] != product["subproduct"]:
        logger.info(f"Switching to {product['subproduct']} from {session.get('current_product', 'None')}")
        session["current_product"] = product["subproduct"]
        session["rounds"][product["subproduct"]] = rounds
    sessions[user_id] = session
    return JSONResponse(content={"response": response})

if __name__ == "__main__":
    logger.info("Starting Nako AI API Server...")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")