import os
import asyncio
import edge_tts
import speech_recognition as sr
from groq import Groq

# Groq se connect kar rahe hain
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# Awaaz bolne ka function
async def bol(text):
    communicate = edge_tts.Communicate(text, "en-IN-NeerjaNeural")
    await communicate.save("jawab.mp3")
    os.system("start jawab.mp3")

# Microphone se sunne ka function
def sun():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Bolo...")
        audio = r.listen(source)
    try:
        text = r.recognize_google(audio, language="hi-IN")
        print("Tumne kaha:", text)
        return text
    except:
        print("Samajh nahi aaya!")
        return ""

# Delulu ka introduction
print("Hello! I am Delulu, your personal assistant.")
name = input("What is your name? ")
print("Hello", name, "! I am ready to help you.")

# Chat history store karne ke liye
chat_history = []

# Jab tak bye na kaho
while True:
    you = sun()
    if you == "":
        continue
    if you == "bye":
        print("Delulu: Goodbye", name, "!")
        break
    
    # Sawaal history mein daalo
    chat_history.append({"role": "user", "content": you})
    
    # Groq ko bhejo
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are Delulu, a smart, witty and helpful personal AI assistant. The user's name is " + name + ". Always remember and use their name."},
        ] + chat_history
    )
    
    # Jawab lo
    reply = response.choices[0].message.content
    
    # History mein daalo
    chat_history.append({"role": "assistant", "content": reply})
    
    # Print karo aur bolwa
    print("Delulu:", reply)
    asyncio.run(bol(reply))