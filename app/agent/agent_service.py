import os
import logging
import json
from typing import Dict, Any, List, Optional
from google import genai
from google.genai import types
from app.data.repository import EventRepository
from app.tools.customer_events_tool import GetCustomerEventHistoryTool

logger = logging.getLogger(__name__)

class ConversationManager:
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def get_or_create_session(self, conversation_id: str, account_number: str) -> Dict[str, Any]:
        if conversation_id not in self.sessions:
            logger.info(f"Creating new conversation session context: {conversation_id} for account {account_number}")
            self.sessions[conversation_id] = {
                "conversation_id": conversation_id,
                "account_number": account_number,
                "history": [],
                "cached_events": None,
                "cached_lookback": 0
            }
        return self.sessions[conversation_id]

class BillingAgentService:
    def __init__(self, repo: EventRepository, system_prompt: str):
        self.repo = repo
        self.system_prompt = system_prompt
        self.conversation_manager = ConversationManager()
        self.tool = GetCustomerEventHistoryTool(repo=repo)

        # Safe key lookup supporting both Local Environment and Colab Secrets managers
        api_key = os.environ.get('GOOGLE_API_KEY', '')
        if not api_key:
            try:
                from google.colab import userdata
                api_key = userdata.get('GOOGLE_API_KEY')
            except (ImportError, ModuleNotFoundError, Exception):
                pass

        if not api_key:
            logger.warning("Warning: GOOGLE_API_KEY not found in local Environment or Colab Userdata Secrets!")

        self.client = genai.Client(api_key=api_key)
        self.model_name = 'gemini-3.5-flash-lite'

    def execute_turn(self, conversation_id: str, account_number: str, prompt: str) -> str:
        session = self.conversation_manager.get_or_create_session(conversation_id, account_number)
        logger.info(f"Executing turn for session {conversation_id}. Prompt: '{prompt}'")

        prompt_lower = prompt.lower()
        is_billing_query = any(k in prompt_lower for k in ["bill", "explain", "charge", "rental", "payment", "credit"])
        requires_90_days = any(k in prompt_lower for k in ["90 days", "ninety days", "three months"])

        requested_lookback = 90 if requires_90_days else 60

        events_list = None
        if is_billing_query:
            if session["cached_events"] is None or requested_lookback > session["cached_lookback"]:
                logger.info(f"Cache miss/expansion required. Invoking tool for account {account_number} ({requested_lookback} days).")
                events_list = self.tool.run({"account_number": account_number, "lookback_days": requested_lookback})
                session["cached_events"] = events_list
                session["cached_lookback"] = requested_lookback
            else:
                logger.info("Cache Hit! Reusing existing retrieved customer event data without querying again.")
                events_list = session["cached_events"]

        enriched_system_instruction = self.system_prompt
        if events_list:
            enriched_system_instruction += f"\n\nCURRENT_RETRIEVED_CUSTOMER_EVENTS_CONTEXT:\n{json.dumps(events_list, indent=2)}\n"

        session["history"].append({"role": "user", "content": prompt})

        contents = []
        for msg in session["history"]:
            contents.append(
                types.Content(
                    role="user" if msg["role"] == "user" else "model",
                    parts=[types.Part.from_text(text=msg["content"])]
                )
            )

        logger.info(f"Invoking LLM Model {self.model_name} for Pass 1 (Initial Generation).")
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=enriched_system_instruction,
                    temperature=0.1,
                )
            )
            initial_answer = response.text.strip()
        except Exception as e:
            logger.error(f"Pass 1 LLM call failed: {e}")
            initial_answer = f"An error occurred while generating response: {e}"

        logger.info("Running self-critique/refinement evaluation block.")
        critique_prompt = f"""Evaluate the following drafted customer billing support response and refine it if needed.

### EVALUATION GUIDELINES:
1. Ensure NO internal JSON schemas, technical keys (e.g., 'StatementGenerated', 'BillCompare', 'field_differences') or database IDs are leaked. Replace them with user-friendly terms.
2. Verify that every stated payment, bill, date, and charge matches exactly with the provided customer events context. DO NOT hallucinate numbers.
3. Make sure the tone is friendly, professional, and clear.

---
### CUSTOMER CONTEXT DATA:
{json.dumps(events_list, indent=2) if events_list else "No context data retrieved."}

### DRAFT RESPONSE TO EVALUATE:
{initial_answer}
---

If the draft response contains no violations, output it exactly. If you find violations or technical jargon, output a refined and cleaned version of the response below:"""

        try:
            refine_response = self.client.models.generate_content(
                model=self.model_name,
                contents=critique_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                )
            )
            refined_answer = refine_response.text.strip()
            logger.info("Self-critique check finalized successfully.")
        except Exception as e:
            logger.error(f"Refinement step failed, falling back to initial answer: {e}")
            refined_answer = initial_answer

        session["history"].append({"role": "assistant", "content": refined_answer})
        return refined_answer
