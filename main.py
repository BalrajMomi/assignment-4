import time
import logging
from app.config import FILEPATH
from app.data.repository import EventRepository
from app.agent.system_prompt import SYSTEM_PROMPT
from app.agent.agent_service import BillingAgentService

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def run_conversation():
    account_number = "731845209617"
    conversation_id = "customer-session-001"

    # Instantiate core systems
    repo = EventRepository(FILEPATH)
    agent_service = BillingAgentService(repo, SYSTEM_PROMPT)

    prompts = [
        "Can you explain my bill?",
        "Why did my bill go up?",
        "Did I make a payment last month?"
    ]

    print("===============================================================")
    print("STARTING EXPORTED MODULAR CUSTOMER BILLING ASSISTANT")
    print(f"Account Number: {account_number}")
    print(f"Conversation ID: {conversation_id}")
    print("===============================================================\n")

    for idx, prompt in enumerate(prompts, start=1):
        print(f"--- TURN {idx} ---")
        print(f"CUSTOMER:\n{prompt}\n")

        response = agent_service.execute_turn(
            conversation_id=conversation_id,
            account_number=account_number,
            prompt=prompt
        )

        print(f"ASSISTANT:\n{response}")
        print("-" * 63 + "\n")
        time.sleep(1)

    print("===============================================================")
    print("CONVERSATION COMPLETED.")
    print("===============================================================")

if __name__ == "__main__":
    run_conversation()
