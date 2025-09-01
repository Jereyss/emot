from highrise import *
from highrise.models import *
from asyncio import run as arun
from flask import Flask
from threading import Thread
from highrise.__main__ import *
from emotes import emote_mapping, paid_emotes, secili_emote, emote_numbers, number_to_emote
import random
import asyncio
import time

class Bot(BaseBot):
    def __init__(self):
        super().__init__()
        self.emote_looping = False
        self.user_emote_loops = {}
        self.loop_task = None



    async def on_start(self, session_metadata: SessionMetadata) -> None:
        print("hi im alive?")
        await self.highrise.tg.create_task(self.highrise.teleport(
            session_metadata.user_id, Position(4, 0.25, 2.5, "FrontRight")))

        if self.loop_task is None or self.loop_task.done():
            self.loop_task = asyncio.create_task(self.emote_loop())
             


    async def on_user_join(self, user: User, position: Position | AnchorPosition) -> None:
        try:
            emote_name = random.choice(list(secili_emote.keys()))
            emote_info = secili_emote[emote_name]
            emote_to_send = emote_info["value"]
            await self.send_emote(emote_to_send, user.id)
        except Exception as e:
            print(f"Error sending emote to user {user.id}: {e}")
  
    async def on_user_leave(self, user: User):
    
        user_id = user.id
        if user_id in self.user_emote_loops:
            await self.stop_emote_loop(user_id)

    async def on_message(self, user_id: str, conversation_id: str, is_new_conversation: bool) -> None:
        """DM mesaj işleme"""
        try:
            response = await self.highrise.get_messages(conversation_id)
            if isinstance(response, GetMessagesRequest.GetMessagesResponse):
                message = response.messages[0].content.strip().lower()
                
                if message == "!emotelist":
                    # Send info message first
                    info_message = "🎭 EMOTE BOT BİLGİ 🎭\n✅ Emote adı veya sayısı yazın (loop başlar)\n⭐ 'stop' yazarak durdurun\n⚠️ Bazı emotlar çalışmayabilir"
                    await self.highrise.send_message(conversation_id, info_message)
                    await asyncio.sleep(1)
                    
                    # Split emote list into chunks for message limit
                    emote_names = list(emote_mapping.keys())
                    chunk_size = 8  # Smaller chunks due to numbers
                    
                    for i in range(0, len(emote_names), chunk_size):
                        chunk = emote_names[i:i+chunk_size]
                        emote_list_with_numbers = []
                        for emote_name in chunk:
                            number = emote_numbers[emote_name]
                            emote_list_with_numbers.append(f"{number}.{emote_name}")
                        
                        emote_list_message = " | ".join(emote_list_with_numbers)
                        await self.highrise.send_message(conversation_id, emote_list_message)
                        await asyncio.sleep(1)  # Small delay between messages
        except Exception as e:
            print(f"DM mesaj işleme hatası: {e}")

  

    async def on_chat(self, user: User, message: str) -> None:
        """On a received room-wide chat."""     
        message = message.strip().lower()
        user_id = user.id
      
        # Check if message is an emote name or number that should start a loop
        if message in emote_mapping:
            if user_id in self.user_emote_loops and self.user_emote_loops[user_id] == message:
                await self.stop_emote_loop(user_id)
            else:
                await self.start_emote_loop(user_id, message)
        elif message in number_to_emote:
            emote_name = number_to_emote[message]
            if user_id in self.user_emote_loops and self.user_emote_loops[user_id] == emote_name:
                await self.stop_emote_loop(user_id)
            else:
                await self.start_emote_loop(user_id, emote_name)
                
        if message == "stop" or message == "dur" or message == "0":
            if user_id in self.user_emote_loops:
                await self.stop_emote_loop(user_id)
                
        if message == "ulti":
            if user_id not in self.user_emote_loops:
                await self.start_random_emote_loop(user_id)
                
        if message == "stop" or message == "dur":
            if user_id in self.user_emote_loops:
                if self.user_emote_loops[user_id] == "ulti":
                    await self.stop_random_emote_loop(user_id)
     

        message = message.strip().lower()

        if "@" in message:
            parts = message.split("@")
            if len(parts) < 2:
                return

            emote_name = parts[0].strip()
            target_username = parts[1].strip()

            if emote_name in emote_mapping:
                response = await self.highrise.get_room_users()
                users = [content[0] for content in response.content]
                usernames = [user.username.lower() for user in users]

                if target_username not in usernames:
                    return

                user_id = next((u.id for u in users if u.username.lower() == target_username), None)
                if not user_id:
                    return

                await self.handle_emote_command(user.id, emote_name)
                await self.handle_emote_command(user_id, emote_name)


        # Single emote trigger (removed because now handled by loop above)


        if message == "!emotelist":
            # Send info message first
            info_message = "🎭 EMOTE BOT BİLGİ 🎭\n✅ Emote adı veya sayısı yazın (loop başlar)\n⭐ 'stop' yazarak durdurun\n⚠️ Bazı emotlar çalışmayabilir"
            await self.highrise.send_whisper(user.id, info_message)
            await asyncio.sleep(1)
            
            # Split emote list into chunks for message limit
            emote_names = list(emote_mapping.keys())
            chunk_size = 8  # Smaller chunks due to numbers
            
            for i in range(0, len(emote_names), chunk_size):
                chunk = emote_names[i:i+chunk_size]
                emote_list_with_numbers = []
                for emote_name in chunk:
                    number = emote_numbers[emote_name]
                    emote_list_with_numbers.append(f"{number}.{emote_name}")
                
                emote_list_message = " | ".join(emote_list_with_numbers)
                await self.highrise.send_whisper(user.id, emote_list_message)
                await asyncio.sleep(1)  # Small delay between messages
    
              
        message = message.strip().lower()

        try:
            if message.lstrip().startswith(("cast")):
                response = await self.highrise.get_room_users()
                users = [content[0] for content in response.content]
                usernames = [user.username.lower() for user in users]
                parts = message[1:].split()
                args = parts[1:]

                if len(args) >= 1 and args[0][0] == "@" and args[0][1:].lower() in usernames:
                    user_id = next((u.id for u in users if u.username.lower() == args[0][1:].lower()), None)

                    if message.lower().startswith("cast"):
                        await self.highrise.send_emote("emote-telekinesis", user.id)
                        await self.highrise.send_emote("emote-gravity", user_id)
        except Exception as e:
            print(f"An error occurred: {e}")
          
        if message.startswith("dans") or message.startswith("dance"):
            try:
                emote_name = random.choice(list(secili_emote.keys()))
                emote_to_send = secili_emote[emote_name]["value"]
                await self.highrise.send_emote(emote_to_send, user.id)
            except:
                print("Dans emote gönderilirken bir hata oluştu.")


#Numaralı emotlar numaralı emotlar
  
    async def handle_emote_command(self, user_id: str, emote_name: str) -> None:
        if emote_name in emote_mapping:
            emote_info = emote_mapping[emote_name]
            emote_to_send = emote_info["value"]

            try:
                await self.highrise.send_emote(emote_to_send, user_id)
            except Exception as e:
                print(f"Error sending emote: {e}")


    async def start_emote_loop(self, user_id: str, emote_name: str) -> None:
        if emote_name in emote_mapping:
            self.user_emote_loops[user_id] = emote_name
            emote_info = emote_mapping[emote_name]
            emote_to_send = emote_info["value"]
            emote_time = emote_info["time"]

            while self.user_emote_loops.get(user_id) == emote_name:
                try:
                    await self.highrise.send_emote(emote_to_send, user_id)
                except Exception as e:
                    if "Target user not in room" in str(e):
                        print(f"{user_id} odada değil, emote gönderme durduruluyor.")
                        break
                await asyncio.sleep(emote_time)

    async def stop_emote_loop(self, user_id: str) -> None:
        if user_id in self.user_emote_loops:
            self.user_emote_loops.pop(user_id)


  
#paid emotes paid emotes paid emote
  
    async def emote_loop(self):
        while True:
            try:
                emote_name = random.choice(list(paid_emotes.keys()))
                emote_to_send = paid_emotes[emote_name]["value"]
                emote_time = paid_emotes[emote_name]["time"]
                
                await self.highrise.send_emote(emote_id=emote_to_send)
                await asyncio.sleep(emote_time)
            except Exception as e:
                print("Error sending emote:", e) 


  
#Ulti Ulti Ulti Ulti Ulti Ulti Ulti

    async def start_random_emote_loop(self, user_id: str) -> None:
        self.user_emote_loops[user_id] = "ulti"
        while self.user_emote_loops.get(user_id) == "ulti":
            try:
                emote_name = random.choice(list(secili_emote.keys()))
                emote_info = secili_emote[emote_name]
                emote_to_send = emote_info["value"]
                emote_time = emote_info["time"]
                await self.highrise.send_emote(emote_to_send, user_id)
                await asyncio.sleep(emote_time)
            except Exception as e:
                print(f"Error sending random emote: {e}")

    async def stop_random_emote_loop(self, user_id: str) -> None:
        if user_id in self.user_emote_loops:
            del self.user_emote_loops[user_id]



  #Genel Genel Genel Genel Genel

    async def send_emote(self, emote_to_send: str, user_id: str) -> None:
        await self.highrise.send_emote(emote_to_send, user_id)
      
    async def on_user_move(self, user: User, pos: Position) -> None:
        """On a user moving in the room."""
        print(f"{user.username} moved to {pos}")

    async def on_whisper(self, user: User, message: str) -> None:
        """On a received room whisper."""
        if await self.is_user_allowed(user) and message.startswith(''):
            try:
                xxx = message[0:]
                await self.highrise.chat(xxx)
            except:
                print("error 3")
  
    async def is_user_allowed(self, user: User) -> bool:
        user_privileges = await self.highrise.get_room_privilege(user.id)
        return user_privileges.moderator or user.username in ["Atekinz", ""]


  
    async def run(self, room_id, token) -> None:
        await __main__.main(self, room_id, token)
class WebServer():

  def __init__(self):
    self.app = Flask(__name__)

    @self.app.route('/')
    def index() -> str:
      return "Alive"

  def run(self) -> None:
    self.app.run(host='0.0.0.0', port=8080)

  def keep_alive(self):
    t = Thread(target=self.run)
    t.start()
    
class RunBot():
  room_id = "685fe9208ab075915779c70e"
  bot_token = "96ecd496bcd8e8b3e75f54c9598dee120bb1cb0e28f8e7bcba0fc9ba274679dd"
  bot_file = "main"
  bot_class = "Bot"

  def __init__(self) -> None:
    self.definitions = [
        BotDefinition(
            getattr(import_module(self.bot_file), self.bot_class)(),
            self.room_id, self.bot_token)
    ] 

  def run_loop(self) -> None:
    while True:
      try:
        arun(main(self.definitions)) 
      except Exception as e:
        import traceback
        print("Caught an exception:")
        traceback.print_exc()
        time.sleep(1)
        continue


if __name__ == "__main__":
  WebServer().keep_alive()

  RunBot().run_loop()