# Customer Billing Assistant Using LangChain & Gemini

An educational, standalone customer billing chatbot assistant designed to help customers query, analyze, and explain account changes, statements, and movie rentals. The project uses Pandas for processing mock transaction data from Excel, LangChain for structural abstraction, and Google's GenAI SDK (Gemini) to perform high-fidelity factual reasoning.

## Table of Contents
1. [Project Architecture](#project-architecture)
2. [Setup & Environment Configuration](#setup--environment-configuration)
3. [How It Works](#how-it-works)
   - [Data Pipeline](#data-pipeline)
   - [LangChain Tool Routing](#langchain-tool-routing)
   - [Duplicate Retrieval Caching](#duplicate-retrieval-caching)
4. [Sample Customer Conversation Walkthrough](#sample-customer-conversation-walkthrough)
5. [Running the Application](#running-the-application)

---

## Project Architecture

```
project/
├── main.py                    # Entry point; executes customer prompts sequentially
├── account_event_mock_data.xlsx # Primary Excel data workbook (mock)
├── requirements.txt           # Python dependency specifications
├── .env.example               # Template environmental variables configuration
├── README.md                  # System overview and instruction manual
└── app/
    ├── config.py              # Loads environment parameters and configuration
    ├── data/
    │   └── repository.py      # EventRepository (Pandas loader, deduplication, sorting)
    ├── tools/
    │   └── customer_events_tool.py # get_customer_event_history Tool
    ├── agent/
    │   ├── system_prompt.py   # Detailed system and persona instructions
    │   └── agent_service.py   # BillingAgentService & ConversationManager (State caching)
```

---

## Setup & Environment Configuration

Ensure you have Python 3.9+ installed.

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up API Credentials (Local)**:
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   Fill in your active Gemini API key:
   ```env
   GOOGLE_API_KEY=AIzaSy...
   ```
   Alternatively, you can export the environment variable directly to your shell:
   ```bash
   export GOOGLE_API_KEY="AIzaSy..."
   ```

---

## How It Works

### Data Pipeline
When the application starts, it reads `account_event_mock_data.xlsx` into memory via Pandas.
* **Timestamp Normalization**: `event_datetime` values are converted to standardized datetime indices.
* **Deduplication**: Synthesizes deterministic unique `event_id` hashes to prevent overlapping records.
* **Payload Serialization**: Decodes nested JSON event detail payloads.

### LangChain Tool Routing
Exactly one tool is declared: **`get_customer_event_history`**. It accesses raw tables safely in Python, preventing model hallucinations.

### Duplicate Retrieval Caching
To prevent redundant API execution, the `ConversationManager` maintains an active memory cache of events for the current session. Follow-up responses bypass tool calls completely, avoiding token waste.

---

### Running the application using Automatic Launch Scripts
We provide automatic launcher files that configure everything for you (creating a clean, isolated virtual environment, installing libraries, running the recommender, and cleaning up afterwards).

#### On macOS / Linux:
1. Open your terminal application.
2. Navigate to the project folder:
   ```bash
   cd path/to/assignment-4
   ```
3. Give the automation script run permission:
   ```bash
   chmod +x run.sh
   ```
4. Run the script:
   ```bash
   ./run.sh
   ```

#### On Windows:
1. Open **Command Prompt** (press `Windows Key + R`, type `cmd`, and hit Enter).
2. Navigate to the folder:
   ```cmd
   cd path\to\assignment-4
   ```
3. Run the batch file:
   ```cmd
   run.bat
   ```

---

## Manual Installation (Alternative)

If you prefer to run the steps manually instead of using the automatic helper scripts:

1. Open your terminal or command prompt inside the project folder.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
3. Activate it:
   * **macOS/Linux:** `source venv/bin/activate`
   * **Windows:** `venv\Scripts\activate`
4. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the recommender:
   ```bash
   python main.py
   ```

