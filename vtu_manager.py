from models.user import User
import requests, json
from datetime import datetime
from uuid import uuid4

# ==========================================
# 1. THE VTU MANAGER CLASS (Business Logic)
# ==========================================
class VTUManager:
    """Handles all actual VTU transactions, database queries, and API calls."""
    base_url = "http://127.0.0.1:8000/ai/v1"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        # "Authorization": "Bearer YOUR_API_TOKEN" # <-- You might need this!
    }
    
    def __init__(self):
        # In the future, you would initialize API keys or database connections here
        self.api_key = "your_api_key_here"  # In production, load from environment
        self.users = {}  # In-memory user storage (use database in production)
        self.current_user = None
        
        
    def set_current_user(self, user):
        """Set the current active user for the session."""
        self.current_user = user
        
    def create_user_api(self, email, initial_balance=1000):
        """Create a new user via API call (simulated)."""
        try:
            # Simulate API call to create user
            print(f"Bot: [API] Creating user account for {email}...")
            
            
            response = requests.post(
                f"{self.base_url}/customers", 
                json={
                    "email": email,
                    "user_type": "tenant_customer",
                    "business_id": 1,
                    "password": uuid4().hex
                },
                headers=self.headers
            )
            
            print(f"Server Status Code: {response.status_code}")
            print(f"Server Raw Response: {response.text}")
            
            if response.status_code != 201:
                print(f"Bot: [API ERROR] Failed to create user: {response.text}")
                return None
            
            response_data = response.json()
            server_uuid = response_data.get("uuid")
            server_email = response_data.get("email")
            server_name = response_data.get("name", "Anonymous")
            server_phone = response_data.get("phone")
            server_user_type = response_data.get("user_type", "tenant_customer")
            
            user = User(server_email, server_uuid, server_name, server_phone, server_user_type, initial_balance)
            # save user email to .vtu.json
            with open(".vtu_profile.json", "w") as f:
                json.dump({"device_id": server_uuid}, f)
            self.users[server_uuid] = user
            
            # Simulate successful API response
            print(f"Bot: [API] User created successfully with balance ₦{initial_balance}")
            user.add_transaction("account_creation", 0, f"Initial balance: ₦{initial_balance}")
            
            return user
            
        except Exception as e:
            print(f"Bot: [API ERROR] Failed to create user: {str(e)}")
            return None
    
    def get_user_api(self, identifier):
        """Retrieve user data via API call (simulated)."""
        try:
            # Simulate API call to get user
            print(f"Bot: [API] Retrieving user data for {identifier}...")
            
            response = requests.get(f"{self.base_url}/customers/{identifier}", headers=self.headers)
            
            if response.status_code != 200:
                print(f"Bot: [API ERROR] Failed to retrieve users: {response.text}")
                return None
            
            response_data = response.json()
            server_uuid = response_data.get("uuid")
            server_email = response_data.get("email")
            server_name = response_data.get("name", "Anonymous")
            server_phone = response_data.get("phone")
            server_user_type = response_data.get("user_type", "tenant_customer")
            
            user = User(server_email, server_uuid, server_name, server_phone, server_user_type)
            self.users[server_uuid] = user
            print(f"Bot: [API] User data retrieved successfully for {server_email}")
            return user
        
        except Exception as e:
            print(f"Bot: [API ERROR] Failed to retrieve user: {str(e)}")
            return None
    
    def update_user_balance_api(self, identifier, new_balance):
        """Update user balance via API call (simulated)."""
        try:
            # Simulate API call to update balance
            print(f"Bot: [API] Updating balance for {identifier}...")
            
            # In real implementation:
            # response = requests.put(f"{self.base_url}/users/{identifier}/balance",
            #                        json={"balance": new_balance},
            #                        headers={"Authorization": f"Bearer {self.api_key}"})
            
            if identifier in self.users:
                old_balance = self.users[identifier].balance
                self.users[identifier].balance = new_balance
                print(f"Bot: [API] Balance updated from ₦{old_balance} to ₦{new_balance}")
                return True
            else:
                print(f"Bot: [API ERROR] User {identifier} not found")
                return False
                
        except Exception as e:
            print(f"Bot: [API ERROR] Failed to update balance: {str(e)}")
            return False
        
    def check_balance(self):
        if not self.current_user:
            print("Bot: Please identify yourself first by providing your phone number.")
            return
            
        print("Bot: [SYSTEM] Querying database for your balance...")
        print(f"Bot: Your current wallet balance is ₦{self.current_user.balance}.")

    def buy_data(self):
        if not self.current_user:
            print("Bot: Please identify yourself first by providing your phone number.")
            return
            
        print("Bot: [SYSTEM] Initializing data purchase protocol...")
        network = input("Bot: Which network? (MTN, Airtel, Glo, 9mobile): ")
        phone = input("Bot: Please enter the phone number: ")
        
        # Check if user has sufficient balance
        data_cost = 1000  # Fixed cost for demo
        if self.current_user.balance < data_cost:
            print(f"Bot: Insufficient balance. You need ₦{data_cost} but only have ₦{self.current_user.balance}.")
            return
            
        print(f"Bot: Processing data for {network} number {phone}...")
        
        # Deduct balance via API
        new_balance = self.current_user.balance - data_cost
        if self.update_user_balance_api(self.current_user.email, new_balance):
            self.current_user.add_transaction("data_purchase", -data_cost, f"Data for {network} - {phone}")
            print("Bot: Transaction successful! Data has been sent.")
            print(f"Bot: Your new balance is ₦{new_balance}.")
        else:
            print("Bot: Transaction failed. Please try again.")

    def transfer_to_agent(self):
        print("Bot: [SYSTEM] Transferring chat to a live customer support agent...")
        # Code to alert a real human goes here
