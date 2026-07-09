Nako AI Negotiation Platform
Version 1 – Proof of Concept
Project Overview

This project is the first version of an AI-powered product negotiation platform inspired by Nibble.

The objective is to allow customers to negotiate product prices with an AI assistant while ensuring that the business never sells below a predefined minimum price.

This version demonstrates the complete negotiation workflow and serves as the foundation for a more scalable Version 2.

Current Project Structure
project/
│
├── app.py
├── newbot.py
├── templates/
│     └── index.html
│
├── products.json
├── .env
├── requirements.txt
└── README.md
What Each File Does
app.py (Flask Frontend)

This file is only responsible for serving the web page.

Responsibilities:

Loads the chat webpage (index.html)
Receives messages from the browser
Sends the user's message to the negotiation API
Returns the AI response back to the webpage

Important: This file does not perform any AI or negotiation logic. It simply forwards requests to the backend.

newbot.py (FastAPI Backend)

This is the core negotiation engine.

It performs all business logic including:

Loading product data
Loading user profiles
Creating product embeddings
Semantic product search using FAISS
Extracting price offers from user messages
Intent classification using GPT
Rule-based price negotiation
AI response generation
Session management
Returning JSON responses to the frontend

This file already runs as a FastAPI application.

products.json

Contains:

Product catalogue
Initial prices
Minimum prices
Product descriptions
User profiles
Sample negotiation scenarios

Currently this acts as a simple database.

Future versions will replace this with PostgreSQL.

index.html

Provides the customer chat interface.

Responsibilities:

Display chat messages
Accept user input
Send requests to the backend
Display AI responses
Current Negotiation Workflow
Customer

↓

Website

↓

Send message

↓

FastAPI Backend

↓

Retrieve Product

↓

Extract Price

↓

Detect Intent

↓

Calculate Counter Offer

↓

Generate AI Response

↓

Return JSON

↓

Website displays response
How the Current Backend Works

For every customer message, the backend performs the following steps:

Step 1

Receive the user's message.

Example:

Can you do $650 for the iPhone 13?

Step 2

Identify which product the customer is referring to.

If an exact match is not found, semantic search (FAISS embeddings) is used.

Step 3

Extract any monetary value from the user's message.

Example:

$650

becomes

650
Step 4

Send the conversation history and latest message to GPT to classify the user's intent.

Possible intents include:

Product inquiry
Price inquiry
Make offer
Reject offer
Accept deal
Unknown
Step 5

Run the negotiation logic.

The backend calculates a counter-offer based on:

Initial product price
Minimum allowed price
Negotiation round
Customer negotiation profile

The AI does not decide pricing.

Pricing is controlled entirely by backend business rules.

Step 6

Send negotiation details to GPT.

GPT generates a natural conversational response while respecting the calculated counter-offer.

Step 7

Store conversation history and negotiation state in memory.

Step 8

Return the final response to the website as JSON.

Example:

{
  "response": "I can do $665 with free shipping 😊"
}
Goal for the Next Version

The current implementation separates the website and negotiation engine using Flask and FastAPI.

The goal of Version 2 is to remove Flask completely and use FastAPI as the single backend.

Tasks for Frontend Integration

The website should communicate directly with the FastAPI API.

The frontend should:

Build the chat interface
Send customer messages to FastAPI
Receive JSON responses
Display the conversation
Preserve the user ID/session across requests

The frontend should not:

Calculate prices
Apply discounts
Make negotiation decisions
Store business logic

All negotiation logic must remain inside the FastAPI backend.

FastAPI Endpoints
POST /negotiate

Example Request

{
  "user_id": "user001",
  "message": "Can you do $650 for the iPhone 13?"
}

Example Response

{
  "response": "I can meet you halfway at $665 😊"
}
Version 2 Architecture

The project will be restructured into a modular production-ready FastAPI application.

backend/

├── app/
│
├── main.py                 # FastAPI application entry point
│
├── api/
│   ├── routes.py           # API endpoints
│   ├── negotiation.py
│   ├── dashboard.py
│   └── health.py
│
├── agents/
│   ├── supervisor.py
│   ├── retrieval.py
│   ├── negotiator.py
│   ├── pricing.py
│   ├── policy.py
│   ├── customer.py
│   └── response.py
│
├── services/
│   ├── embeddings.py
│   ├── session.py
│   ├── product_service.py
│   ├── llm_service.py
│   └── database.py
│
├── models/
│   ├── request.py
│   ├── response.py
│   ├── product.py
│   ├── negotiation.py
│   └── merchant.py
│
├── prompts/
│   ├── intent_prompt.txt
│   ├── negotiation_prompt.txt
│   └── response_prompt.txt
│
├── config/
│   ├── settings.py
│   └── constants.py
│
├── data/
│   └── products.json
│
├── tests/
│
├── requirements.txt
│
└── README.md
Planned Improvements in Version 2

The new architecture will introduce:

Modular FastAPI structure
Multi-agent AI architecture
LangGraph orchestration
PostgreSQL database
Redis session management
Merchant dashboard
Configurable negotiation policies
Customer profiling
Dynamic pricing strategies
Analytics dashboard
Inventory integration
Authentication and authorization
Improved prompt management
Scalable REST APIs
Merchant Dashboard (Future)

The dashboard will allow merchants to configure negotiation behaviour without modifying code.

Features will include:

Product management
Price management
Minimum acceptable price
Maximum discount percentage
Negotiation round limits
Coupon configuration
Free shipping rules
Trade-in options
AI negotiation tone
Negotiation analytics

The FastAPI backend will read these configurations dynamically so that negotiation behaviour can be updated without changing the application logic.

Summary

Version 1 demonstrates a working AI negotiation system using:

FastAPI
GPT-4
FAISS semantic search
Rule-based pricing
In-memory session management

Version 2 will transform the project into a production-ready AI negotiation platform with a modular FastAPI architecture, multi-agent orchestration, merchant configuration, persistent storage, and direct integration with both the customer website and merchant dashboard.