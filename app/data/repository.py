import os
import json
import logging
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class EventRepository:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.df = pd.DataFrame()
        self.load_and_initialize()

    def load_and_initialize(self) -> None:
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Mock data file not found at: {self.file_path}")
        
        logger.info(f"Loading workbook events from: {self.file_path}")
        df = pd.read_excel(self.file_path, sheet_name='AccountEvents').copy()
        df['account_number'] = df['account_number'].astype(str).str.strip()
        df['event_datetime'] = pd.to_datetime(df['event_datetime'])
        
        # Synthesize deterministic unique event_id
        df['event_id'] = df.apply(lambda row: f"EVT-{row['account_number']}-{int(pd.Timestamp(row['event_datetime']).timestamp())}-{row.name}", axis=1)
        
        # Deduplicate using event_id
        df = df.drop_duplicates(subset=['event_id'], keep='first')
        
        # Parse payload strings into dict objects
        parsed_payloads = []
        for val in df['payload']:
            if isinstance(val, str):
                try:
                    parsed_payloads.append(json.loads(val))
                except Exception as e:
                    logger.error(f"Failed to parse payload: {val}. Error: {e}")
                    parsed_payloads.append({})
            elif isinstance(val, dict):
                parsed_payloads.append(val)
            else:
                parsed_payloads.append({})
        
        df['parsed_payload'] = parsed_payloads
        self.df = df
        logger.info(f"Loaded and verified {len(self.df)} events successfully.")

    def get_events_for_account(
        self, 
        account_number: str, 
        lookback_days: int = 60, 
        reference_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        account_str = str(account_number).strip()
        if not account_str:
            raise ValueError("Account number must be specified and cannot be empty.")
            
        account_df = self.df[self.df['account_number'] == account_str].copy()
        if account_df.empty:
            logger.warning(f"No events found for account: {account_str}")
            return []
            
        if reference_date is None:
            reference_date = account_df['event_datetime'].max()
            
        cutoff_date = reference_date - timedelta(days=lookback_days)
        filtered_df = account_df[
            (account_df['event_datetime'] >= cutoff_date) &
            (account_df['event_datetime'] <= reference_date)
        ].copy()
        
        filtered_df = filtered_df.sort_values(by='event_datetime', ascending=True)
        
        events = []
        for _, row in filtered_df.iterrows():
            events.append({
                'event_id': row['event_id'],
                'account_number': row['account_number'],
                'event_datetime': row['event_datetime'].isoformat(),
                'event_type': row['event_type'],
                'payload': row['parsed_payload']
            })
            
        logger.info(f"Retrieved {len(events)} events for account {account_str} in lookback window of {lookback_days} days.")
        return events
