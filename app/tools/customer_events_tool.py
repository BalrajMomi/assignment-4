import time
import logging
from langchain.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type, List, Dict, Any
from app.data.repository import EventRepository

logger = logging.getLogger(__name__)

class CustomerEventHistoryInput(BaseModel):
    account_number: str = Field(
        description="Required 12-digit customer account number stored as a string."
    )
    lookback_days: int = Field(
        default=60,
        description="Optional lookback period in days to filter account history. Defaults to 60."
    )

class GetCustomerEventHistoryTool(BaseTool):
    name: str = "get_customer_event_history"
    description: str = (
        "Retrieves the event history for a specific customer account. Use this tool whenever "
        "a customer asks about their bill, statement details, payments, credits, charges, "
        "or changes in their account balance. Returns events in chronological order."
    )
    args_schema: Type[BaseModel] = CustomerEventHistoryInput
    repo: EventRepository = Field(exclude=True)

    def _run(self, account_number: str, lookback_days: int = 60) -> List[Dict[str, Any]]:
        start_time = time.time()
        logger.info(f"Tool {self.name} invoked for account: {account_number} with lookback_days: {lookback_days}")
        try:
            events = self.repo.get_events_for_account(
                account_number=account_number,
                lookback_days=lookback_days
            )
            duration = time.time() - start_time
            logger.info(f"Tool {self.name} completed successfully in {duration:.4f}s. Retrieved {len(events)} events.")
            return events
        except Exception as e:
            logger.error(f"Tool {self.name} failed during execution: {e}")
            return [{"error": str(e)}]
