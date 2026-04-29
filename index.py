from bot import VTUChatbot
from vtu_manager import VTUManager

if __name__ == "__main__":
    # 1. Initialize the business logic manager
    vtu_service = VTUManager()
    
    # 2. Initialize the AI, passing in the manager
    bot = VTUChatbot(intents_filepath="intents.json", vtu_manager=vtu_service)
    
    # 3. Start the application
    bot.start_chat()