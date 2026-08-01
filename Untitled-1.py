"""
main.py
-------
Ye entry point hai — jab tu 'python main.py' chalayega, ye file chalegi.
Ye ek simple command loop hai jo user ke command ke hisaab se
sahi module ko call karta hai.

Ye poora Delulu system nahi hai — ye sirf ek EXPERIMENT hai taaki tu
dekh sake ki 5 modules (Brain, Memory, Planner, Coding Agent, Web
Research) ek doosre ke saath kaise baat karte hain. Isko apne asli
Delulu project mein copy-paste mat karna — pehle line by line samajh,
phir apne style mein khud likh.
"""

from brain import ask_llm
from memory import save_memory, recall_memory
from planner import make_plan, print_plan
from coding_agent import read_file, write_file, delete_file
from web_research import web_search


def main():
    print("=== Delulu Practice v0.1 ===")
    print("Commands: chat | plan | remember | recall | write | read | delete | search | exit\n")

    while True:
        command = input("delulu> ").strip().lower()

        if command == "exit":
            print("Bye!")
            break

        elif command == "chat":
            user_input = input("You: ")
            reply = ask_llm(user_input)
            print(f"Delulu: {reply}")
            # Har conversation ko memory mein bhi save kar dete hain
            save_memory(f"User said: {user_input} | Delulu replied: {reply}", tag="chat")

        elif command == "plan":
            goal = input("Goal: ")
            steps = make_plan(goal)
            print_plan(steps)

        elif command == "remember":
            text = input("What should I remember?: ")
            tag = input("Tag (press enter for 'general'): ") or "general"
            save_memory(text, tag)
            print("[OK] Saved to memory.")

        elif command == "recall":
            keyword = input("Search keyword (or press enter for all): ") or None
            results = recall_memory(keyword=keyword)
            print(f"\n[FOUND {len(results)} MEMORIES]")
            for r in results:
                print(f"  - ({r['tag']}) {r['text']}")
            print()

        elif command == "write":
            path = input("File path (inside sandbox/): ")
            content = input("Content: ")
            print(write_file(path, content))

        elif command == "read":
            path = input("File path: ")
            print(read_file(path))

        elif command == "delete":
            path = input("File path to delete: ")
            print(delete_file(path))

        elif command == "search":
            query = input("Search query: ")
            print(web_search(query))

        else:
            print("Unknown command. Try: chat | plan | remember | recall | write | read | delete | search | exit")


if __name__ == "__main__":
    main()
    """
brain.py
--------
Ye asli "Brain" hai — Groq API ko call karke LLM se response leta hai.
Baaki sab modules (planner, coding_agent) isi function ko use karte hain
jab bhi unhe "sochna" (reasoning) padta hai.

Isko ek alag file mein rakhne ka fayda: agar kal Groq se hatke koi aur
API (OpenAI, Anthropic) use karna ho, to sirf yahi ek file badalni padegi —
baaki poora system waise ka waisa chalega.
"""

import os
from groq import Groq

# API key environment variable se aati hai (setx se set kiya hua).
# Kabhi bhi key ko seedha code mein mat likhna — screenshot ya git push
# mein leak ho sakti hai.
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"


def ask_llm(prompt: str, system_prompt: str = "You are a helpful AI assistant.") -> str:
    """
    LLM ko ek prompt bhejta hai aur uska text response return karta hai.

    messages list mein do roles hote hain:
    - "system": LLM ko uska overall behaviour batata hai
    - "user": actual sawaal / instruction
    """
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content
"""
memory.py
---------
Long-term memory ka sabse simple version: ek JSON file jisme har memory
ek dictionary entry ke roop mein save hoti hai.

Production-grade agents (jaise LangChain) vector databases (FAISS, Chroma)
use karte hain taaki "semantic search" ho sake — matlab agent similar
meaning wali purani baatein dhoondh sake, exact keyword match ke bina.
Abhi ke liye hum JSON se shuru kar rahe hain kyunki:
1. Setup zero hai (koi extra library install nahi karni)
2. Logic samajhna easy hai
3. Baad mein isi interface ko vector DB se replace kar sakte ho bina
   baaki code todhe
"""

import json
import os
from datetime import datetime

MEMORY_FILE = "delulu_practice/sandbox/memory.json"


def _ensure_file_exists():
    """Agar memory file exist nahi karti, to empty list ke saath bana do."""
    os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
    if not os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "w") as f:
            json.dump([], f)


def save_memory(text: str, tag: str = "general"):
    """
    Ek naya memory entry add karta hai.
    Har entry mein: text (jo yaad rakhna hai), tag (category), aur timestamp.
    """
    _ensure_file_exists()
    with open(MEMORY_FILE, "r") as f:
        memories = json.load(f)

    memories.append({
        "text": text,
        "tag": tag,
        "timestamp": datetime.now().isoformat()
    })

    with open(MEMORY_FILE, "w") as f:
        json.dump(memories, f, indent=2)


def recall_memory(keyword: str = None, tag: str = None) -> list:
    """
    Purani memories wapas laata hai.
    - keyword diya hai to sirf wahi entries jinme woh word ho
    - tag diya hai to sirf uss category ki entries
    - dono na diye to sab kuch return karega
    """
    _ensure_file_exists()
    with open(MEMORY_FILE, "r") as f:
        memories = json.load(f)

    results = memories
    if tag:
        results = [m for m in results if m["tag"] == tag]
    if keyword:
        results = [m for m in results if keyword.lower() in m["text"].lower()]

    return results
"""
planner.py
----------
Planner ka kaam hai: user ka ek bada, vague goal lena
(jaise "mera project organize kar do") aur usse chhote,
executable steps mein todna.

Real AI agents (jaise AutoGPT) ye LLM se hi karwate hain — LLM ko prompt
dete hain "is goal ko steps mein todo" aur LLM JSON list return karta hai.
Yahan hum wahi pattern use karenge, brain.py (LLM wrapper) ko call karke.
"""

from brain import ask_llm
import json


PLANNER_PROMPT = """You are a task planning module.
Break the following goal into 3-6 clear, ordered, actionable steps.
Return ONLY a JSON list of strings, nothing else.

Goal: {goal}
"""


def make_plan(goal: str) -> list:
    """
    Goal ko LLM ke paas bhejta hai aur ordered steps ki list wapas laata hai.
    Agar LLM ka response valid JSON na ho, to hum fallback ke roop mein
    poore response ko ek single step maan lete hain — taaki program crash
    na ho.
    """
    prompt = PLANNER_PROMPT.format(goal=goal)
    response = ask_llm(prompt)

    try:
        steps = json.loads(response)
        if isinstance(steps, list):
            return steps
    except json.JSONDecodeError:
        pass

    # Fallback: agar JSON parse fail ho jaye
    return [response]


def print_plan(steps: list):
    """Plan ko readable format mein terminal pe dikhata hai."""
    print("\n[PLAN]")
    for i, step in enumerate(steps, start=1):
        print(f"  {i}. {step}")
    print()
    """
coding_agent.py
---------------
Ye module file system pe kaam karta hai — read, write, delete.
Har WRITE ya DELETE operation security.py se permission maangta hai.
Read operations safe maane jaate hain (koi damage nahi karte), so unpe
confirmation nahi lagti.

Ye principle real-world AI coding agents (Claude Code, Cursor, etc.) mein
bhi follow hota hai: read freely, but confirm before you change anything.
"""

import os
from security import request_permission, is_within_safe_zone, SAFE_ZONE


def read_file(path: str) -> str:
    """File padhta hai aur content return karta hai."""
    if not os.path.exists(path):
        return f"[ERROR] File not found: {path}"
    with open(path, "r") as f:
        return f.read()


def write_file(path: str, content: str) -> str:
    """
    File likhta hai — lekin pehle security check karta hai.
    Agar file already exist karti hai, action "overwrite_file" maana jata
    hai (zyada risky), warna "write_file" (naya file, low risk).
    """
    action = "overwrite_file" if os.path.exists(path) else "write_file"

    if action == "overwrite_file":
        allowed = request_permission("overwrite_file", path)
        if not allowed:
            return "[DENIED] Overwrite permission not granted."

    if not is_within_safe_zone(path):
        return f"[BLOCKED] '{path}' is outside the safe zone: {SAFE_ZONE}"

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    return f"[OK] Wrote to {path}"


def delete_file(path: str) -> str:
    """File delete karta hai — hamesha confirmation ke saath, koi exception nahi."""
    allowed = request_permission("delete_file", path)
    if not allowed:
        return "[DENIED] Delete permission not granted."

    if os.path.exists(path):
        os.remove(path)
        return f"[OK] Deleted {path}"
    return f"[ERROR] File not found: {path}""""
security.py
------------
Ye module Delulu ka "gatekeeper" hai.
Coding Agent jo bhi risky kaam kare (file delete, file overwrite, shell command),
usse pehle is module se permission maangni padegi.

Design principle: default DENY, explicit ALLOW.
Matlab jab tak user "yes" nahi bolta, koi bhi destructive action nahi hoga.
"""

# Ye set define karta hai ki kaunse folders/files "safe zone" mein hain.
# Iske bahar koi bhi write/delete allowed nahi — ye laptop ko accidental
# damage se bachata hai.
SAFE_ZONE = "delulu_practice/sandbox"

# Kaunse actions ko "high risk" mana jaye — inpe hamesha confirmation lagegi.
HIGH_RISK_ACTIONS = {"delete_file", "overwrite_file", "run_shell_command"}


def is_within_safe_zone(path: str) -> bool:
    """
    Check karta hai ki diya gaya path SAFE_ZONE ke andar hai ya nahi.
    os.path.abspath se hum relative paths (../../etc) ka trick block karte hain.
    """
    import os
    target = os.path.abspath(path)
    zone = os.path.abspath(SAFE_ZONE)
    return target.startswith(zone)


def request_permission(action: str, target: str) -> bool:
    """
    Har high-risk action ke liye user se explicit confirmation leta hai.
    Ye function True/False return karta hai — coding_agent.py isko check
    kiye bina koi bhi risky operation nahi karega.
    """
    if action not in HIGH_RISK_ACTIONS:
        # Low-risk actions (jaise file read) ko seedha allow kar sakte hain.
        return True

    if not is_within_safe_zone(target):
        print(f"[SECURITY] BLOCKED: '{target}' safe zone ke bahar hai. Action denied.")
        return False

    answer = input(f"[SECURITY] Agent chahta hai: {action} on '{target}'. Allow? (yes/no): ")
    return answer.strip().lower() == "yes""""
web_research.py
----------------
Web search integration. Abhi ye stub hai (real search API call nahi kar
raha) kyunki API key setup alag se karna padega — logic samajhne ke liye
structure yahan hai, real service (Serper, Tavily, SerpAPI) wire karna
sirf ek function ke andar API call daalna hai.
"""

import os


def web_search(query: str) -> str:
    """
    Real implementation mein: yahan requests.get() se search API
    (jaise Tavily ya Serper) ko call karoge aur top results return karoge.

    Abhi placeholder hai taaki tu poora system bina search API key ke
    bhi test kar sake.
    """
    api_key = os.environ.get("SEARCH_API_KEY")
    if not api_key:
        return f"[STUB] Would search the web for: '{query}' (SEARCH_API_KEY not set)"

    # Yahan real API call aayega, jab tu key set kare:
    # import requests
    # resp = requests.get("https://api.tavily.com/search",
    #                      params={"q": query, "api_key": api_key})
    # return resp.json()
    return f"[TODO] Wire real search API call here for: '{query}'"