import os
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

print("Hello! I am Delulu, your personal assistant.")
name = input("What is your name? ")
print("Hello", name, "! I am ready to help you.")
chat_history = []
while True:
    you = input("You: ")
    chat_history.append({"role": "user", "content": you})
    if you == "bye":
        print("Delulu: Goodbye", name, "!")
        break
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
        {"role": "system", "content": "You are Delulu, a smart, witty and helpful personal AI assistant. You talk like a cool friend — not too formal, not too casual. The user's name is " + name + ". Always remember and use their name."}
    
] + chat_history
    )
    reply = response.choices[0].message.content
    chat_history.append({"role": "assistant", "content": reply})
    print("Delulu:", reply)