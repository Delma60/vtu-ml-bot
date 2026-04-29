import os
import json
import pickle
import random
import numpy as np
import nltk
from nltk.stem.lancaster import LancasterStemmer
import requests  # For API calls

import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import Dense

from vtu_manager import VTUManager  

import os
import json
import uuid


class VTUChatbot:
    """Handles NLP, Model Training, and Chat interface."""
    
    def __init__(self, intents_filepath, vtu_manager):
        self.stemmer = LancasterStemmer()
        self.intents_filepath = intents_filepath
        self.vtu_manager = vtu_manager  # Pass the manager in so the bot can use it
        
        self.user_anchor = None
        
        
        # Action mappings linking intents to VTUManager methods
        self.action_mappings = {
            "check_balance": self.vtu_manager.check_balance,
            "buy_data": self.vtu_manager.buy_data,
            "technical_support": self.vtu_manager.transfer_to_agent
        }

        self.words = []
        self.labels = []
        self.training = []
        self.output = []
        self.model = None
        self.data = None

        self._load_intents()
        self._process_data()
        self._build_model()

    def _load_intents(self):
        with open(self.intents_filepath) as file:
            self.data = json.load(file)

    def _process_data(self):
        """Loads cached data or processes the raw JSON into Keras-ready arrays."""
        if os.path.exists("data.pickle"):
            with open("data.pickle", "rb") as f:
                self.words, self.labels, self.training, self.output = pickle.load(f)
        else:
            docs_x = []
            docs_y = []

            for intent in self.data['intents']:
                for pattern in intent['patterns']:
                    wrds = nltk.word_tokenize(pattern)
                    self.words.extend(wrds)
                    docs_x.append(wrds) 
                    docs_y.append(intent['tag'])
                    
                if intent['tag'] not in self.labels:
                    self.labels.append(intent['tag'])

            self.words = [self.stemmer.stem(w.lower()) for w in self.words if w not in ["?", "!", ".", ","]]
            self.words = sorted(list(set(self.words)))
            self.labels = sorted(self.labels)

            out_empty = [0 for _ in range(len(self.labels))]

            for x, doc in enumerate(docs_x):
                bag = []
                wrds = [self.stemmer.stem(w.lower()) for w in doc]
                for w in self.words:
                    bag.append(1 if w in wrds else 0)
                    
                output_row = out_empty[:]
                output_row[self.labels.index(docs_y[x])] = 1
                
                self.training.append(bag)
                self.output.append(output_row)

            self.training = np.array(self.training)
            self.output = np.array(self.output)

            with open("data.pickle", "wb") as f:
                pickle.dump((self.words, self.labels, self.training, self.output), f)

    def _build_model(self):
        """Loads the saved Keras model or builds and trains a new one."""
        if os.path.exists("chatbot_model.keras"):
            self.model = load_model("chatbot_model.keras")
        else:
            self.model = Sequential([
                Dense(8, input_shape=(len(self.training[0]),), activation='relu'),
                Dense(8, activation='relu'),
                Dense(len(self.output[0]), activation='softmax')
            ])
            self.model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
            self.model.fit(self.training, self.output, epochs=200, batch_size=8, verbose=1)
            self.model.save("chatbot_model.keras")

    def _bag_of_words(self, s):
        """Converts user text into a mathematical array for the neural network."""
        bag = [0 for _ in range(len(self.words))]
        s_words = nltk.word_tokenize(s)
        s_words = [self.stemmer.stem(word.lower()) for word in s_words]
        
        for se in s_words:
            for i, w in enumerate(self.words):
                if w == se:
                    bag[i] = 1
                    
        return np.array([bag])

    def start_chat(self):
        """The main loop that handles user interaction."""
        print("\n--- VTU AI Assistant ---")
        print("Welcome to our Virtual Top-Up service!")
        
        file_path = ".vtu_profile.json"
        
        # 1. Try to load an existing saved email
        if os.path.exists(file_path):
            with open(file_path, "r") as file:
                data = json.load(file)
                saved_uuid = data.get("uuid")
                
                if saved_uuid:
                    print(f"Bot: [SYSTEM] Found saved profile for {saved_uuid}. Verifying...")
                    user = self.vtu_manager.get_user_api(saved_uuid)
                    
                    if user:
                        self.vtu_manager.set_current_user(user)
                        self.user_anchor = saved_uuid
                        print(f"Bot: Welcome back! Your account is ready.")
                    else:
                        print("Bot: [API] Saved profile could not be verified. Please log in again.")
                        self.user_anchor = None

        # 2. User Session Management (If no profile exists, or verification failed)
        while not self.user_anchor:
            email_input = input("Bot: To get started, please enter your email (e.g., john.doe@example.com): ").strip()
            
            # Basic email validation
            if not email_input or "@" not in email_input:
                print("Bot: Please enter a valid email address.")
                continue
                
            # Try to get existing user or create new one via your Laravel API
            user = self.vtu_manager.get_user_api(email_input)
            if not user:
                print("Bot: I don't recognize that email. Let me create an account for you...")
                user = self.vtu_manager.create_user_api(email_input)
                if not user:
                    print("Bot: Sorry, I couldn't create your account. Please try again.")
                    continue
            
            if not user.uuid:
                print("Bot: [SYSTEM ERROR] The server did not return a UUID for this account.")
                continue
            
            # Successfully fetched/created! Set state and save to hidden file.
            self.vtu_manager.set_current_user(user)
            self.user_anchor = user.uuid
            
            with open(file_path, "w") as file:
                json.dump({"uuid": self.user_anchor}, file, indent=4)
                
            print(f"Bot: Account linked! Welcome, {self.user_anchor}.")
            # Note: Update `user.balance` below to match your actual User class attribute if it differs
            # print(f"Bot: Current balance: ₦{user.balance}")
        
        # 3. Main Chat Loop
        print("\n--- Bot is ready! Start talking (type 'quit' to stop, 'switch' to change user) ---")
        while True:
            inp = input("You: ")
            if inp.lower() == "quit":
                break
            elif inp.lower() == "switch":
                # Allow user to switch accounts by deleting the saved profile and restarting
                self.vtu_manager.current_user = None
                self.user_anchor = None
                if os.path.exists(file_path):
                    os.remove(file_path) 
                print("Bot: Switching user...")
                self.start_chat()  
                return
            
            # Predict the intent
            results = self.model.predict(self._bag_of_words(inp), verbose=0)[0]
            results_index = np.argmax(results)
            tag = self.labels[results_index]
            
            # Action & Response Logic
            if results[results_index] > 0.7:
                if tag in self.action_mappings:
                    # Trigger the specific VTUManager function
                    self.action_mappings[tag]() 
                else:
                    # Trigger a standard text response
                    for tg in self.data["intents"]:
                        if tg['tag'] == tag:
                            responses = tg['responses']
                    print("Bot:", random.choice(responses))
            else:
                print("Bot: I didn't quite get that. Could you try rephrasing?")

def get_device_id():
    """Fetches the existing Device ID or generates a new one."""
    file_path = ".vtu_profile.json"
    
    # 1. Check if the user already has a profile saved on this device
    if os.path.exists(file_path):
        with open(file_path, "r") as file:
            data = json.load(file)
            return data.get("device_id", "unknown_user")
            
    # 2. If no profile exists, generate a brand new unique ID
    # This creates an ID that looks like "USR-9F86D081884C"
    new_id = f"USR-{uuid.uuid4().hex[:12].upper()}"
    
    # 3. Save it to a hidden file so the bot remembers them next time
    with open(file_path, "w") as file:
        json.dump({"device_id": new_id}, file, indent=4)
        
    return new_id