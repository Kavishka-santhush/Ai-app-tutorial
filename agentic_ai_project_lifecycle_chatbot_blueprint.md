# Agentic AI Project Lifecycle & Customer Support Chatbot Blueprint

**Source Video:** *AI Project එකක තියෙන්න ඕනෙම දේවල් | AI Project Lifecycle* by **CodePRO LK**  
**Goal:** A step-by-step architectural and implementation guide for building a production-ready Agentic AI application (using a Customer Support Chatbot as the core example).

---

## 📌 Project Overview: Customer Support Agentic Chatbot

To understand how an AI application goes from an idea to a live production system, this guide uses a **Customer Support AI Chatbot** as the practical example. Unlike a basic LLM wrapper that only answers static questions, an **Agentic AI Chatbot** can:
* Understand customer intent and maintain conversation history (memory).
* Use external tools/APIs (e.g., checking order status, searching a knowledge base/RAG, processing refunds, or creating support tickets).
* Enforce safety rules (guardrails) so it doesn't hallucinate or reveal sensitive data.
* Be deployed reliably with monitoring and automated updates.

---

## 🛠️ Recommended Tech Stack (Standard Industry Setup)

While the video focuses on the universal lifecycle and architectural steps, here is the standard modern stack typically used to implement each layer of this blueprint:

* **Programming Language:** Python (Backend & AI logic) / TypeScript or JavaScript (Frontend)
* **LLM & Agent Framework:** OpenAI API / Anthropic Claude / Google Gemini + LangChain, LangGraph, LlamaIndex, or OpenAI Agents SDK
* **Memory & Database:** PostgreSQL or Redis (Short-term & long-term conversation state), Vector Database like Pinecone, Qdrant, or ChromaDB (for Knowledge Base / RAG)
* **Backend Framework:** FastAPI (Python) with REST APIs & Server-Sent Events (SSE) / WebSockets for streaming responses
* **Frontend Framework:** React / Next.js or Streamlit/Chainlit (for rapid prototyping)
* **Guardrails & Evaluation:** Guardrails AI, NeMo Guardrails, Pydantic (structured outputs), Pytest, RAGAS, or Promptfoo
* **Observability:** LangSmith, Langfuse, Arize Phoenix, or OpenTelemetry
* **DevOps & Deployment:** Docker, GitHub Actions (CI/CD), AWS / GCP / DigitalOcean / Render

---

## 🚀 The 5 Phases & 15 Steps of an AI Project Lifecycle

### 🔹 PHASE 1: PLAN
*Laying the foundation before writing production AI code.*

#### 1. Define the Problem
* **Objective:** Clearly identify what the AI app solves, who the users are, and what success looks like.
* **Chatbot Example:** 
  * *Problem:* Customer support agents are overwhelmed with repetitive queries (order tracking, return policies, product FAQs).
  * *Scope:* Build an AI assistant that answers policy questions accurately and looks up live order statuses, escalating complex issues to a human.
  * *Success Metrics:* Resolution rate, response latency, and answer accuracy.

#### 2. Set Up the Project
* **Objective:** Initialize the development environment, version control, and dependency management.
* **Key Actions:**
  * Initialize a Git repository (`.gitignore` configured to exclude `.env` files and secrets).
  * Set up a Python virtual environment (`venv`, `uv`, or `poetry`).
  * Manage API keys and environment variables securely using `.env`.

#### 3. Design the Code Structure
* **Objective:** Organize the codebase modularly so AI logic, tools, APIs, and UI are cleanly separated.
* **Recommended Folder Structure:**
  ```text
  customer-support-agent/
  ├── app/
  │   ├── agent/          # LLM setup, system prompts, agent graph/loop
  │   ├── tools/          # Custom functions (order_lookup, faq_search, etc.)
  │   ├── memory/         # Session & chat history management
  │   ├── guardrails/     # Input/output validation rules
  │   ├── api/            # FastAPI routes and schemas
  │   └── core/           # Config, logging, environment settings
  ├── frontend/           # Chat UI application
  ├── tests/              # Unit tests & AI evaluation datasets
  ├── Dockerfile          # Container configuration
  ├── requirements.txt    # Project dependencies
  └── .env.example        # Template for environment variables
  ```

---

### 🔹 PHASE 2: BUILD
*Developing the core intelligence, capabilities, and user interface.*

#### 4. Integrate the LLM
* **Objective:** Connect the application to a Large Language Model and craft the core system instructions.
* **Key Actions:**
  * Configure API connections to your chosen LLM provider.
  * Write a clear **System Prompt** defining the chatbot's persona, tone (helpful, polite, concise), and boundaries.
  * Configure model parameters (`temperature`, `max_tokens`, structured output schemas).

#### 5. Add Tools and Agentic Behavior
* **Objective:** Upgrade the LLM from a passive text generator into an **Agent** capable of taking actions.
* **Chatbot Example Features (Tools):**
  * `search_knowledge_base(query)`: Searches company policies, shipping rules, and FAQs (RAG).
  * `get_order_status(order_id)`: Queries the database/API to fetch real-time delivery status.
  * `create_support_ticket(user_id, issue)`: Logs an issue for human follow-up if the bot cannot resolve it.
* **Agentic Loop:** The LLM decides *which* tool to call based on the user's message, reads the tool's output, and formulates a natural response.

#### 6. Add Memory and State
* **Objective:** Enable multi-turn conversations where the bot remembers context.
* **Types of Memory:**
  * **Short-Term Memory (Session State):** Remembering earlier messages in the current chat (e.g., the user gave their Order ID two messages ago).
  * **Long-Term Memory (Persistent State):** Storing past interactions, user preferences, or previous support tickets in a database across different sessions.

#### 7. Build the Backend
* **Objective:** Wrap the AI agent in a reliable, scalable web API.
* **Key Actions:**
  * Build REST endpoints (e.g., `POST /chat`, `GET /history/{session_id}`) using FastAPI.
  * Implement **Streaming** (SSE/WebSockets) so users see tokens appear in real time rather than waiting for the full response.
  * Add rate limiting, authentication, and error handling.

#### 8. Build the Frontend
* **Objective:** Create an intuitive user interface for customers to interact with the agent.
* **Key Features:**
  * Clean chat window with message bubbles (User vs. AI).
  * Typing indicators / streaming text rendering and Markdown support.
  * Session management (New Chat, Chat History) and feedback buttons (👍 / 👎).

---

### 🔹 PHASE 3: HARDEN
*Ensuring the AI application is safe, accurate, and debuggable before public release.*

#### 9. Implement Guardrails
* **Objective:** Protect the system and users from harmful, off-topic, or inaccurate outputs.
* **Key Actions:**
  * **Input Guardrails:** Block prompt injections, jailbreak attempts, profanity, or completely unrelated topics (e.g., asking the support bot to write code or political essays).
  * **Output Guardrails:** Prevent leaking PII (Personally Identifiable Information), internal system prompts, or hallucinated discount promises.

#### 10. Test and Evaluate
* **Objective:** Measure AI quality systematically rather than relying on "vibe checks."
* **Key Actions:**
  * **Traditional Testing:** Unit tests for tools and API endpoints.
  * **AI Evaluation (Evals):** Create a golden dataset of sample customer questions and expected behaviors. Evaluate:
    * *Tool Selection Accuracy:* Did the agent call the right tool with the right arguments?
    * *Groundedness / Faithfulness:* Is the answer strictly based on retrieved company data without hallucination?
    * *Helpfulness & Tone:* Does the response meet customer support standards?

#### 11. Add Observability
* **Objective:** Gain full visibility into what happens inside the AI agent during every request.
* **Key Metrics & Traces:**
  * **Tracing:** Step-by-step logs of prompts, LLM reasoning, tool inputs/outputs, and final responses.
  * **Cost & Token Usage:** Track input/output tokens per conversation to manage API expenses.
  * **Latency:** Measure time-to-first-token (TTFT) and total response duration.

---

### 🔹 PHASE 4: SHIP
*Packaging and deploying the application reliably to production.*

#### 12. Containerize the Application
* **Objective:** Package the app and all its dependencies so it runs identically anywhere.
* **Key Actions:**
  * Write a `Dockerfile` for the backend (and frontend if self-hosted).
  * Use `docker-compose.yml` to orchestrate the app alongside databases (e.g., PostgreSQL, Redis) locally and in staging.

#### 13. Create the CI/CD Pipeline
* **Objective:** Automate testing, building, and deployment whenever code changes.
* **Key Actions:**
  * Set up automated workflows (e.g., GitHub Actions) that run linters, unit tests, and AI evals on every pull request.
  * Automatically build and push Docker images to a container registry upon merging to `main`.

#### 14. Deploy to Production
* **Objective:** Make the application live and accessible to real users.
* **Key Actions:**
  * Deploy containers to a cloud platform (AWS ECS/EC2, Google Cloud Run, DigitalOcean, etc.).
  * Configure HTTPS/SSL, custom domains, production environment secrets, and auto-scaling rules.

---

### 🔹 PHASE 5: OPERATE
*Continuous improvement after launch.*

#### 15. Review Failures and Improve
* **Objective:** Use real-world user data to iteratively refine the AI system.
* **Key Actions:**
  * Monitor observability dashboards for high latency, tool errors, or guardrail triggers.
  * Review conversations where users gave a thumbs-down (👎) or escalated to a human agent.
  * Add failed edge cases back into your evaluation dataset, refine system prompts, improve knowledge base documents, or add new tools.

---

## 💡 Step-by-Step Learning Roadmap (For Building with an AI Assistant)

If you are building this step-by-step while learning, follow this incremental order:
1. **Milestone 1 (CLI Bot):** Set up Python + LLM API in the terminal (Steps 2–4).
2. **Milestone 2 (Tool-Using Agent):** Add 2 mock Python functions (`check_order`, `search_faq`) and let the LLM call them (Step 5).
3. **Milestone 3 (Conversational Memory):** Store chat messages in a list/database so it remembers context (Step 6).
4. **Milestone 4 (Web App):** Wrap the agent in FastAPI and connect a simple React or Streamlit UI (Steps 7–8).
5. **Milestone 5 (Safety & Tracing):** Add basic input/output checks and connect an observability tool like Langfuse or LangSmith (Steps 9–11).
6. **Milestone 6 (Deployment):** Dockerize the app and deploy it to the cloud (Steps 12–14).