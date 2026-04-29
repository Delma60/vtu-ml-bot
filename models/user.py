from datetime import datetime
from typing import List, Dict, Any, Optional

class User:
    """Represents a VTU system user, mapped directly to the Laravel backend User model."""
    
    def __init__(self, email: str, uuid: str = None, name: str = "Anonymous", phone: Optional[str] = None, user_type: str = "tenant_customer", initial_balance: float = 0.0):
        # Core identifiers matching the $fillable array in User.php
        self.email = email
        self.name = name
        self.phone = phone
        self.user_type = user_type
        self.uuid = uuid
        
        # Representing the wallet() relationship
        self.balance = initial_balance
        
        # Representing the transactions() relationship locally
        self.transaction_history: List[Dict[str, Any]] = []
        
        self.created_at = datetime.now()
        self.last_active = datetime.now()
        
    def add_transaction(self, transaction_type: str, amount: float, details: str = ""):
        """Add a transaction to the user's history and update activity."""
        transaction = {
            "type": transaction_type,
            "amount": amount,
            "details": details,
            "timestamp": datetime.now()
        }
        self.transaction_history.append(transaction)
        self.last_active = datetime.now()

    def is_super_admin(self) -> bool:
        return self.user_type == "admin"

    def is_business_admin(self) -> bool:
        return self.user_type == "tenant"

    def is_customer(self) -> bool:
        # Note: Your PHP code has a typo 'tentant_customer', 
        # using the correct spelling 'tenant_customer' here.
        return self.user_type == "tenant_customer"
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert user to dictionary for API/JSON serialization."""
        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "user_type": self.user_type,
            "wallet": {
                "balance": self.balance
            },
            "transactions": [
                {
                    "type": t["type"],
                    "amount": t["amount"],
                    "details": t["details"],
                    "timestamp": t["timestamp"].isoformat()
                } for t in self.transaction_history
            ],
            "created_at": self.created_at.isoformat(),
            "last_active": self.last_active.isoformat()
        }